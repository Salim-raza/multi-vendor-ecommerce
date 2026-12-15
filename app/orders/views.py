from django.db.models import Prefetch
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from app.accounts.permission import IsCustomer, IsVendor
from .models import Order, OrderItem
from .permissions import IsVendorOrAdmin
from .serializers import (
    OrderCreateSerializer,
    OrderDetailSerializer,
    VendorOrderSerializer,
    OrderItemSerializer,
    OrderItemStatusUpdateSerializer,
    OrderCancelSerializer,
)


@extend_schema(tags=["Orders"])
class OrderCreateView(generics.CreateAPIView):
    serializer_class = OrderCreateSerializer
    permission_classes = [IsCustomer]

    @extend_schema(
        tags=["Orders"],
        request=OrderCreateSerializer,
        responses={201: OrderDetailSerializer},
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        response_serializer = OrderDetailSerializer(order, context={"request": request})
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(tags=["Orders"])
class CustomerOrderListView(generics.ListAPIView):
    serializer_class = OrderDetailSerializer
    permission_classes = [IsCustomer]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        return Order.objects.filter(user=self.request.user).prefetch_related("items")


@extend_schema(tags=["Orders"])
class OrderRetrieveView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        user = self.request.user
        if user.is_staff:
            return Order.objects.prefetch_related("items")
        if user.role == "VENDOR":
            return (
                Order.objects.filter(items__vendor=user)
                .distinct()
                .prefetch_related(
                    Prefetch(
                        "items",
                        queryset=OrderItem.objects.filter(vendor=user),
                    )
                )
            )
        return Order.objects.filter(user=user).prefetch_related("items")

    def get_serializer_class(self):
        user = self.request.user
        if user.is_authenticated and user.role == "VENDOR" and not user.is_staff:
            return VendorOrderSerializer
        return OrderDetailSerializer


@extend_schema(tags=["Orders"])
class VendorOrderListView(generics.ListAPIView):
    serializer_class = VendorOrderSerializer
    permission_classes = [IsVendor]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        return (
            Order.objects.filter(items__vendor=self.request.user)
            .distinct()
            .prefetch_related(
                Prefetch(
                    "items",
                    queryset=OrderItem.objects.filter(vendor=self.request.user),
                )
            )
        )


@extend_schema(tags=["Orders"])
class OrderItemStatusUpdateView(generics.UpdateAPIView):
    serializer_class = OrderItemStatusUpdateSerializer
    permission_classes = [IsVendorOrAdmin]
    http_method_names = ["patch", "options", "head"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return OrderItem.objects.none()
        user = self.request.user
        if user.is_staff:
            return OrderItem.objects.select_related("order")
        return OrderItem.objects.filter(vendor=user).select_related("order")

    @extend_schema(tags=["Orders"], responses={200: OrderItemSerializer})
    def patch(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        item = serializer.save()
        response_serializer = OrderItemSerializer(item, context={"request": request})
        return Response(response_serializer.data, status=status.HTTP_200_OK)


@extend_schema(tags=["Orders"])
class OrderCancelView(generics.UpdateAPIView):
    serializer_class = OrderCancelSerializer
    permission_classes = [IsCustomer]
    http_method_names = ["patch", "options", "head"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Order.objects.none()
        return Order.objects.filter(user=self.request.user).prefetch_related("items")

    @extend_schema(tags=["Orders"], responses={200: OrderDetailSerializer})
    def patch(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        response_serializer = OrderDetailSerializer(order, context={"request": request})
        return Response(response_serializer.data, status=status.HTTP_200_OK)
