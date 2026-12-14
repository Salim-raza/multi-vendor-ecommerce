from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from app.accounts.permission import IsVendor
from app.product.models import Product
from app.product.serializers import ProductSerializer
from .models import Store
from .serializers import StoreSerializer


@extend_schema(tags=["Stores"])
class StoreListCreateView(generics.ListCreateAPIView):
    queryset = Store.objects.select_related("vendor")
    serializer_class = StoreSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsVendor()]
        return [AllowAny()]

    def perform_create(self, serializer):
        serializer.save(vendor=self.request.user)


@extend_schema(tags=["Stores"])
class MyStoreView(generics.RetrieveAPIView):
    serializer_class = StoreSerializer
    permission_classes = [IsVendor]

    def get_object(self):
        return get_object_or_404(Store.objects.select_related("vendor"), vendor=self.request.user)


@extend_schema(tags=["Stores"])
class StoreDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = StoreSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    http_method_names = ["get", "patch", "delete", "options", "head"]

    def get_permissions(self):
        if self.request.method in ("PATCH", "DELETE"):
            return [IsVendor()]
        return [AllowAny()]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Store.objects.none()
        if self.request.method in ("PATCH", "DELETE"):
            return Store.objects.filter(vendor=self.request.user).select_related("vendor")
        return Store.objects.select_related("vendor")

    def perform_update(self, serializer):
        old_logo = serializer.instance.logo
        old_logo_name = old_logo.name if old_logo else None
        storage = old_logo.storage if old_logo else None
        instance = serializer.save()
        if (
            "logo" in serializer.validated_data
            and old_logo_name
            and old_logo_name != (instance.logo.name if instance.logo else None)
        ):
            storage.delete(old_logo_name)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.products.exists():
            return Response(
                {"error": "Cannot delete store while it has existing products."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        logo = instance.logo
        logo_name = logo.name if logo else None
        storage = logo.storage if logo else None
        self.perform_destroy(instance)
        if logo_name:
            storage.delete(logo_name)
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=["Stores"])
class StoreProductListView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    authentication_classes = []

    def get_queryset(self):
        store = get_object_or_404(Store, pk=self.kwargs["pk"])
        return Product.objects.filter(store=store)


@extend_schema(tags=["Stores"])
class MyStoreProductListView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsVendor]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Product.objects.none()
        store = get_object_or_404(Store, vendor=self.request.user)
        return Product.objects.filter(store=store)
