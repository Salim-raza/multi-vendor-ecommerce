from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.response import Response
from app.accounts.permission import IsCustomer
from .serializers import WishlistSerializer
from app.product.models import Product
from .models import Wishlist


@extend_schema(tags=["Wishlist"])
class WishlistListCreateView(generics.ListCreateAPIView):
    serializer_class = WishlistSerializer
    permission_classes = [IsCustomer]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Wishlist.objects.none()
        return Wishlist.objects.filter(user=self.request.user).select_related("product")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


@extend_schema(tags=["Wishlist"])
class WishlistRetrieveDestroyView(generics.RetrieveDestroyAPIView):
    serializer_class = WishlistSerializer
    permission_classes = [IsCustomer]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Wishlist.objects.none()
        return Wishlist.objects.filter(user=self.request.user).select_related("product")


@extend_schema(tags=["Wishlist"], responses={200: OpenApiTypes.OBJECT})
class WishlistCheckView(generics.GenericAPIView):
    serializer_class = WishlistSerializer
    permission_classes = [IsCustomer]

    def get(self, request, *args, **kwargs):
        product = get_object_or_404(Product, pk=self.kwargs["product_id"])
        item = Wishlist.objects.filter(user=request.user, product=product).first()
        return Response(
            {
                "in_wishlist": item is not None,
                "wishlist_item_id": str(item.id) if item else None,
            },
            status=status.HTTP_200_OK,
        )
