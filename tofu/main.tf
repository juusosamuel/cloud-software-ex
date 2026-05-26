terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "6.8.0"
    }
  }
}

provider "google" {
  project = "css-juuso-2025"
  region  = "europe-north1"
  zone    = "europe-north1-a"
}


variable "vm_name_input" {
  type        = string
  default     = "vm"
}

variable "db_name_input" {
  type        = string
  default     = "db"
}

variable "db_password" {
  type        = string
  sensitive   = true
}

resource "google_compute_network" "custom_vpc" {
  name                    = "tf-vpc"
  auto_create_subnetworks = false
}

resource "google_compute_subnetwork" "custom_subnet" {
  name          = "tf-vpc-subnet"
  ip_cidr_range = "10.0.1.0/24"
  network       = google_compute_network.custom_vpc.id
  region        = "europe-north1"
}

resource "google_compute_firewall" "allow_http" {
  name    = "allow-http-firewall"
  network = google_compute_network.custom_vpc.name

  allow {
    protocol = "tcp"
    ports    = ["80"]
  }

  source_ranges = ["0.0.0.0/0"]
}


resource "google_compute_global_address" "private_ip_address" {
  provider = google

  name          = "private-ip-address"
  purpose       = "VPC_PEERING"
  address_type  = "INTERNAL"
  prefix_length = 16
  network       = google_compute_network.custom_vpc.id
}

resource "google_service_networking_connection" "private_vpc_connection" {
  network                 = google_compute_network.custom_vpc.id
  service                 = "servicenetworking.googleapis.com"
  reserved_peering_ranges = [google_compute_global_address.private_ip_address.name]
}

resource "google_compute_instance" "vm" {
  name         = var.vm_name_input
  machine_type = "f1-micro"
  zone         = "europe-north1-a"

  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-13"
    }
  }

  network_interface {
    network    = google_compute_network.custom_vpc.id
    subnetwork = google_compute_subnetwork.custom_subnet.id
    access_config {}
  }

  labels = {
    course = "css-gcp"
  }

  metadata_startup_script = <<-EOT
    #!/bin/bash
    sudo apt-get update
    sudo apt-get install -y nginx
    sudo systemctl start nginx
    sudo systemctl enable nginx
  EOT

}


resource "google_sql_database_instance" "db" {
  name             = var.db_name_input
  database_version = "POSTGRES_17"
  region           = "europe-north1"

  depends_on = [google_service_networking_connection.private_vpc_connection]

  settings {
    tier    = "db-f1-micro"

    availability_type = "ZONAL"

    ip_configuration {
      ipv4_enabled    = false
      private_network = google_compute_network.custom_vpc.id
    }
  }

  deletion_protection = false
}

resource "google_sql_user" "postgres_user" {
  name     = "postgres"
  instance = google_sql_database_instance.db.name
  password = var.db_password
}



output "vm_name" {
  description = "The instance name of the VM."
  value       = google_compute_instance.vm.name
}

output "public_ip" {
  description = "The public IP of the VM."
  value       = google_compute_instance.vm.network_interface[0].access_config[0].nat_ip
}

output "cloudsql_instance_name" {
  description = "The name of the CloudSQL instance."
  value       = google_sql_database_instance.db.name
}

output "cloudsql_private_ip" {
  description = "The private IP of the CloudSQL instance."
  value       = google_sql_database_instance.db.private_ip_address
}