from django.urls import path
from .views import (
    StoreListCreateView,
    MyStoreView,
    StoreDetailView,
    StoreProductListView,
    MyStoreProductListView,
)

urlpatterns = [
    path("list_create/", StoreListCreateView.as_view(), name="store-list-create"),
    path("my-store/", MyStoreView.as_view(), name="store-my-detail"),
    path("my-store/products/", MyStoreProductListView.as_view(), name="store-my-products"),
    path("<uuid:pk>/", StoreDetailView.as_view(), name="store-detail"),
    path("<uuid:pk>/products/", StoreProductListView.as_view(), name="store-products"),
]
