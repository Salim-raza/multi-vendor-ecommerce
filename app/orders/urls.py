from django.urls import path
from .views import (
    OrderCreateView,
    CustomerOrderListView,
    OrderRetrieveView,
    VendorOrderListView,
    OrderItemStatusUpdateView,
    OrderCancelView,
)

urlpatterns = [
    path("", OrderCreateView.as_view(), name="order-create"),
    path("my-orders/", CustomerOrderListView.as_view(), name="order-my-list"),
    path("vendor-orders/", VendorOrderListView.as_view(), name="order-vendor-list"),
    path("items/<uuid:pk>/status/", OrderItemStatusUpdateView.as_view(), name="order-item-status"),
    path("<uuid:pk>/cancel/", OrderCancelView.as_view(), name="order-cancel"),
    path("<uuid:pk>/", OrderRetrieveView.as_view(), name="order-detail"),
]
