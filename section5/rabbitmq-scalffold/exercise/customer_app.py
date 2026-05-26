from types import SimpleNamespace
import pika
import json
from db_and_event_definitions import CustomerEvent
import time
import logging

from xprint import xprint


class CustomerEventConsumer:

    def __init__(self, customer_id):
        # Do not edit the init method.
        # Set the variables appropriately in the methods below.
        self.customer_id = customer_id
        self.connection = None
        self.channel = None
        self.temporary_queue_name = None
        self.customer_events = []
        self.customer_events_exchange = "customer_events_exchange"

    def initialize_rabbitmq(self):
        # To implement - Initialize the RabbitMq connection, channel, exchange and queue here
        xprint("CustomerEventConsumer {}: initialize_rabbitmq() called".format(self.customer_id))
        self.connection = pika.BlockingConnection(pika.ConnectionParameters(host='localhost'))
        self.channel = self.connection.channel()

        # Declare the topic exchange to ensure it exists
        self.channel.exchange_declare(exchange=self.customer_events_exchange, exchange_type='topic', durable=True)

        # Declare a temporary, exclusive queue for this specific customer instance.
        # RabbitMQ will assign a random name and delete it when the consumer disconnects.
        result = self.channel.queue_declare(queue='', exclusive=True)
        self.temporary_queue_name = result.method.queue

        # Bind the queue to the exchange with a customer-specific routing key
        binding_key = f"customer.{self.customer_id}"
        self.channel.queue_bind(
            exchange=self.customer_events_exchange,
            queue=self.temporary_queue_name,
            routing_key=binding_key
        )
        xprint(f"CustomerEventConsumer {self.customer_id}: Bound queue '{self.temporary_queue_name}' with key '{binding_key}'")

    def handle_event(self, ch, method, properties, body):
        # To implement - This is the callback that is passed to "on_message_callback" when a message is received
        xprint("CustomerEventConsumer {}: handle_event() called".format(self.customer_id))
        event_data = json.loads(body)
        customer_event = CustomerEvent(**event_data)
        
        # Append the received event to the list
        self.customer_events.append(customer_event)
        xprint(f"CustomerEventConsumer {self.customer_id}: Appended event. Total events: {len(self.customer_events)}")
        
        # Acknowledge that the message has been successfully processed
        ch.basic_ack(delivery_tag=method.delivery_tag)

    def start_consuming(self):
        # To implement - Start consuming from Rabbit
        xprint("CustomerEventConsumer {}: start_consuming() called".format(self.customer_id))
        self.channel.basic_consume(
            queue=self.temporary_queue_name,
            on_message_callback=self.handle_event
        )
        try:
            self.channel.start_consuming()
        except KeyboardInterrupt:
            self.close()

            
    def close(self):
        # Do not edit this method
        try:
            if self.channel is not None:
                print("CustomerEventConsumer {}: Closing".format(self.customer_id))
                self.channel.stop_consuming()
                time.sleep(1)
                self.channel.close()
            if self.connection is not None:
                self.connection.close()
        except Exception as e:
            print("CustomerEventConsumer {}: Exception {} on close()"
                  .format(self.customer_id, e))
            pass
