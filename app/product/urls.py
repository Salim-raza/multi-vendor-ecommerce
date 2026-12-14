from django.urls import path
from .views import (
    ProductListView,
    ProductCreateView,
    ProductRetrieveView,
    ProductUpdateView,
    ProductDeleteView,
    ProductSearchAPIView,
)

urlpatterns = [
    path("", ProductListView.as_view(), name="product-list"),
    path("search/", ProductSearchAPIView.as_view(), name="product-search"),
    path("create/", ProductCreateView.as_view(), name="product-create"),
    path("<slug:slug>/", ProductRetrieveView.as_view(), name="product-retrieve"),
    path("<slug:slug>/update/", ProductUpdateView.as_view(), name="product-update"),
    path("<slug:slug>/delete/", ProductDeleteView.as_view(), name="product-delete"),
]
