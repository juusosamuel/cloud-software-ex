import json
import pika
from xprint import xprint
import json
import time
from db_and_event_definitions import (
    CUSTOMERS_DATABASE,
    RIDES_DATABASE,
    TicketEvent,
    CustomerEvent,
)
from xprint import xprint


class TicketWorker:

    def __init__(self, worker_id):
        # Do not edit the init method.
        # Set the variables appropriately in the methods below.
        self.connection = None
        self.channel = None
        self.worker_id = worker_id
        self.ticket_event_exchange = "ticket_events_exchange"
        self.queue_name = "ticket_event"
        self.queue_name_suffixes = ["1", "2"]
        self.dead_letter_exchange = "ticket_events_dead_letter_exchange"
        self.dead_letter_queue = "ticket_events_dead_letter_queue"
        self.dead_letter_routing_key = "ticket_events_dead_letter_routing_key"
        self.ticket_events = []
        self.customer_event_producer = None
        self.customer_db = CUSTOMERS_DATABASE
        self.rides_db = RIDES_DATABASE

    def initialize_rabbitmq(self):
        # To implement - Initialize the RabbitMQ connection, channel, exchanges and queues here
        # Also initialize the customer_event_producer used for publishing customer events
        xprint("TicketWorker {}: initialize_rabbitmq() called".format(self.worker_id))
        self.connection = pika.BlockingConnection(
            pika.ConnectionParameters(host='localhost'))
        self.channel = self.connection.channel()

        self.channel.exchange_declare(exchange=self.dead_letter_exchange, exchange_type='direct', durable=True)
        self.channel.queue_declare(queue=self.dead_letter_queue, durable=True)
        self.channel.queue_bind(exchange=self.dead_letter_exchange, queue=self.dead_letter_queue, routing_key=self.dead_letter_routing_key)

        # Setup Consistent Hash Exchange for ticket events
        self.channel.exchange_declare(exchange=self.ticket_event_exchange, exchange_type='x-consistent-hash', durable=True)

        # Declare the worker's queue with dead-lettering arguments
        queue_args = {"x-dead-letter-exchange": self.dead_letter_exchange, "x-dead-letter-routing-key": self.dead_letter_routing_key}
        self.channel.queue_declare(queue=self.queue_name, durable=True, arguments=queue_args)

        # Bind the queue to the hash exchange with a weight (e.g., '1')
        self.channel.queue_bind(exchange=self.ticket_event_exchange, queue=self.queue_name, routing_key='1')

        # Initialize the producer for sending customer events
        self.customer_event_producer = CustomerEventProducer(self.connection, self.worker_id)
        self.customer_event_producer.initialize_rabbitmq()
        xprint(f"TicketWorker {self.worker_id}: RabbitMQ initialized.")



    def handle_ticket_event(self, ch, method, properties, body):
        # To implement - This is the callback that is passed to "on_message_callback" when a message is received
        xprint("TicketWorker {}: handle_event() called".format(self.worker_id))
        # Handle the application logic and the publishing of events here
        try:
            ticket_data = json.loads(body)
            customer_id = ticket_data.get('customer_id')
            ride_number = ticket_data.get('ride_number')

            if customer_id not in self.customer_db or ride_number not in self.rides_db:
                xprint("Validation failed: Unknown customer or ride. Rejecting message to dead-letter queue.")
                ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)
                return

            ticket_event = TicketEvent(**ticket_data)
            self.ticket_events.append(ticket_event)

            customer = self.customer_db[customer_id]
            ride = self.rides_db[ride_number]
            status = ""
            remaining_balance = customer['balance']

            if customer['balance'] >= ride['price']:
                status = "approved"
                remaining_balance -= ride['price']
                self.customer_db[customer_id]['balance'] = remaining_balance
            else:
                status = "rejected"
            
            customer_event = CustomerEvent(
                customer_id=customer_id, status=status, remaining_balance=remaining_balance,
                timestamp=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
            )
            self.customer_event_producer.publish_customer_event(customer_event)
            
            ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception as e:
            xprint(f"Error processing message: {e}. Rejecting to dead-letter queue.")
            ch.basic_reject(delivery_tag=method.delivery_tag, requeue=False)

    def start_consuming(self):
        # To implement - Start consuming from Rabbit
        xprint("TicketWorker {}: start_consuming() called".format(self.worker_id))
        # Use self.worker_id as suffix for queue name
        self.channel.basic_consume(queue=self.queue_name, on_message_callback=self.handle_ticket_event)
        try:
            self.channel.start_consuming()
        except KeyboardInterrupt:
            self.close()

    def close(self):
        # Do not edit this method
        try:
            xprint("Closing worker with id = {}".format(self.worker_id))
            self.channel.stop_consuming()
            time.sleep(1)
            self.channel.close()
            self.customer_event_producer.close()
            time.sleep(1)
            self.connection.close()
        except Exception as e:
            print(
                "Exception {} when closing worker with id = {}".format(
                    e, self.worker_id
                )
            )


class CustomerEventProducer:

    def __init__(self, connection, worker_id):
        # Do not edit the init method.
        self.worker_id = worker_id
        # Reusing connection created in TicketWorker
        self.channel = connection.channel()
        self.customer_event_exchange = "customer_events_exchange"

    def initialize_rabbitmq(self):
        # To implement - Initialize the RabbitMq connection, channel, exchange and queue here
        xprint(
            "CustomerEventProducer {}: initialize_rabbitmq() called".format(
                self.worker_id
            )
        )
        self.channel.exchange_declare(exchange=self.customer_event_exchange, exchange_type='topic', durable=True)

    def publish_customer_event(self, customer_event):
        xprint(
            "{}: CustomerEventProducer: Publishing customer event {}".format(
                self.worker_id, vars(customer_event)
            )
        )
        # To implement - publish a message to the Rabbitmq here
        # Use json.dumps(vars(customer_event)) to convert the ticket_event object to JSON
        message_body = json.dumps(vars(customer_event))

        routing_key = f"customer.{customer_event.customer_id}"

        self.channel.basic_publish(
            exchange=self.customer_event_exchange,
            routing_key=routing_key,
            body=message_body
        )
        xprint(f"Published event with routing key '{routing_key}' to exchange '{self.customer_event_exchange}'")

    def close(self):
        # Do not edit this method
        self.channel.close()
