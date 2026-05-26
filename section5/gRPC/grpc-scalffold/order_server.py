from concurrent import futures
import logging
import sys

import grpc
from proto import order_pb2
from proto import order_pb2_grpc
from proto import delivery_pb2
from proto import delivery_pb2_grpc

FOOD_MENU = ["chips", "fish", "burger", "pizza", "pasta", "salad"]
DRINK_MENU = ["water", "fizzy drink", "juice", "smoothie", "coffee", "beer"]
DESSERT_MENU = [
    "ice cream",
    "chocolate cake",
    "cheese cake",
    "brownie",
    "pancakes",
    "waffles",
]


class Order(order_pb2_grpc.OrderServiceServicer):
    def __init__(self, port, delivery_target):
        self.port = port
        # Create a gRPC channel for the delivery service with round-robin load balancing
        self.channel = grpc.insecure_channel(
            delivery_target,
            options=[("grpc.lb_policy_name", "round_robin")],
        )
        self.delivery_stub = delivery_pb2_grpc.DeliveryServiceStub(self.channel)

    def _call_delivery_service(self, order_id, distance):
        """Helper function to call the delivery service."""
        delivery_request = delivery_pb2.DeliveryRequest(
            orderID=order_id, distance=distance
        )
        delivery_response = self.delivery_stub.ScheduleDelivery(delivery_request)
        return delivery_response

    def _prepare_item_messages(self, items):
        """Helper function to create the repeated itemMessage field."""
        return [order_pb2.items(itemName=item) for item in items]

    def FoodOrder(self, request, context):
        """Handles food order requests."""
        for item in request.items:
            if item not in FOOD_MENU:
                return order_pb2.OrderResponse(
                    orderID=request.orderID,
                    status=order_pb2.OrderResponse.REJECTED,
                    itemMessage=self._prepare_item_messages(request.items),
                    message="Invalid item(s)",
                )

        delivery_response = self._call_delivery_service(request.orderID, request.distance)

        return order_pb2.OrderResponse(
            orderID=request.orderID,
            status=delivery_response.status,
            itemMessage=self._prepare_item_messages(request.items),
            message=delivery_response.message,
            trackingCode=delivery_response.trackingCode,
            deliveryServerPort=delivery_response.server_port,
        )

    def DrinkOrder(self, request, context):
        """Handles drink order requests."""
        for item in request.items:
            if item not in DRINK_MENU:
                return order_pb2.OrderResponse(
                    orderID=request.orderID,
                    status=order_pb2.OrderResponse.REJECTED,
                    itemMessage=self._prepare_item_messages(request.items),
                    message="Invalid item(s)",
                )

        delivery_response = self._call_delivery_service(request.orderID, request.distance)

        return order_pb2.OrderResponse(
            orderID=request.orderID,
            status=delivery_response.status,
            itemMessage=self._prepare_item_messages(request.items),
            message=delivery_response.message,
            trackingCode=delivery_response.trackingCode,
            deliveryServerPort=delivery_response.server_port,
        )

    def DessertOrder(self, request, context):
        """Handles dessert order requests."""
        for item in request.items:
            if item not in DESSERT_MENU:
                return order_pb2.OrderResponse(
                    orderID=request.orderID,
                    status=order_pb2.OrderResponse.REJECTED,
                    itemMessage=self._prepare_item_messages(request.items),
                    message="Invalid item(s)",
                )

        delivery_response = self._call_delivery_service(request.orderID, request.distance)

        return order_pb2.OrderResponse(
            orderID=request.orderID,
            status=delivery_response.status,
            itemMessage=self._prepare_item_messages(request.items),
            message=delivery_response.message,
            trackingCode=delivery_response.trackingCode,
            deliveryServerPort=delivery_response.server_port,
        )

    def MealOrder(self, request, context):
        """Handles meal order requests."""
        if len(request.items) != 3:
            return order_pb2.OrderResponse(
                orderID=request.orderID,
                status=order_pb2.OrderResponse.REJECTED,
                itemMessage=self._prepare_item_messages(request.items),
                message="Invalid item(s)",
            )

        food, drink, dessert = request.items
        if food not in FOOD_MENU or drink not in DRINK_MENU or dessert not in DESSERT_MENU:
            return order_pb2.OrderResponse(
                orderID=request.orderID,
                status=order_pb2.OrderResponse.REJECTED,
                itemMessage=self._prepare_item_messages(request.items),
                message="Invalid item(s)",
            )

        delivery_response = self._call_delivery_service(request.orderID, request.distance)

        return order_pb2.OrderResponse(
            orderID=request.orderID,
            status=delivery_response.status,
            itemMessage=self._prepare_item_messages(request.items),
            message=delivery_response.message,
            trackingCode=delivery_response.trackingCode,
            deliveryServerPort=delivery_response.server_port,
        )


def serve():
    if len(sys.argv) < 3:
        print("Usage: python order_server.py <PORT> <DELIVERY_TARGET>")
        sys.exit(1)

    port = sys.argv[1]
    delivery_target = sys.argv[2]
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    order_pb2_grpc.add_OrderServiceServicer_to_server(
        Order(port, delivery_target), server
    )
    server.add_insecure_port("[::]:" + port)
    server.start()
    print(f"Order gRPC server running on port {port}...")
    server.wait_for_termination()


if __name__ == "__main__":
    logging.basicConfig()
    serve()