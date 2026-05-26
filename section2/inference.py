import os
import gdown
import zipfile
from google.cloud import storage
from google.cloud import aiplatform

project_id = ""
location_id = 'europe-north1'

storage_client = storage.Client(project=project_id)

def deploy(bucket_name, model_name):
        """
        Setups the bucket, deploys the Vertex AI model and endpoint for image classification.

        Args:
        -----
        bucket_name : str
                Name of the Cloud Storage bucket to create and use for model artifacts
        model_name : str
                Name to use for the model registration and deployment

        Returns:
        --------
        endpoint handler
        """
        # Your implementation here
        output_zip = "/tmp/model_artifacts.zip"
        unzip_dir = "/tmp/"
        
        # Download from Google Drive
        gdown.download(
            "",
            output_zip,
            quiet=True,
            fuzzy=True
        )

        with zipfile.ZipFile(output_zip, "r") as zip_ref:
            zip_ref.extractall(unzip_dir)
        
        files_to_upload = [
            "model/model.mar",
            "model/resnet-18-custom-handler.pt",
            "model/custom_handler.py",
            "model/index_to_name.json"
        ]

        bucket = storage_client.create_bucket(bucket_or_name=bucket_name, location=location_id)

        for file_name in files_to_upload:
            destination_filename = os.path.basename(file_name)
        
            blob = bucket.blob(f"{model_name}/{destination_filename}")
            
            source_filepath = os.path.join(unzip_dir, file_name)
            
            blob.upload_from_filename(source_filepath)
            print(f" - Uploaded {source_filepath} to {blob.name}")


        artifact_uri = f"gs://{bucket_name}/{model_name}"

        aiplatform.init(project=project_id, location=location_id)
        model = aiplatform.Model.upload(display_name=model_name,
                                        artifact_uri = artifact_uri,
                                        serving_container_image_uri='europe-docker.pkg.dev/vertex-ai/prediction/pytorch-cpu.2-4:latest')


        endpoint_name = f"{model_name}_endpoint"

        endpoint = aiplatform.Endpoint.create(display_name=endpoint_name)
        endpoint.deploy(
            model=model,
            deployed_model_display_name=model_name,
            machine_type="n1-highcpu-2",
            min_replica_count=1,
            max_replica_count=1,
            traffic_split={"0": 100}
        )
        
        return endpoint



def destroy(endpoint_handler):
        """
        Cleans up the Vertex AI resources by deleting the bucket, endpoint and model.

        Args:
        -----
        endpoint_handler: The endpoint handler to delete.
        """
        # Your implementation here
        destroy = endpoint_handler.list_models()[0]
        model_id = destroy.model
        
        model_resource = aiplatform.Model(model_name=model_id)
        
        artifact_uri = model_resource.uri
        
        bucket_name = artifact_uri.split("/")[2]

        endpoint_handler.undeploy_all()
        endpoint_handler.delete()
        model_resource.delete()

        try:
            bucket = storage_client.get_bucket(bucket_name)
            bucket.delete(force=True)
        except Exception as e:
            print(f"Error deleting bucket: {e}")
