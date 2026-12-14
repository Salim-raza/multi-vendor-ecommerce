from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.response import Response
from app.accounts.permission import IsCustomer
from .models import Cart, CartItem
from .serializers import (
    CartSerializer,
    CartItemSerializer,
    CartItemAddSerializer,
    CartItemUpdateSerializer,
)


@extend_schema(tags=["Cart"])
class CartDetailView(generics.RetrieveAPIView):
    serializer_class = CartSerializer
    permission_classes = [IsCustomer]

    def get_object(self):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        return Cart.objects.prefetch_related("items__product").get(pk=cart.pk)


@extend_schema(tags=["Cart"])
class CartItemAddView(generics.CreateAPIView):
    serializer_class = CartItemAddSerializer
    permission_classes = [IsCustomer]

    @extend_schema(
        tags=["Cart"],
        request=CartItemAddSerializer,
        responses={201: CartItemSerializer},
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart_item = serializer.save()
        response_serializer = CartItemSerializer(cart_item, context={"request": request})
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(tags=["Cart"])
class CartItemDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsCustomer]
    http_method_names = ["get", "patch", "delete", "options", "head"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return CartItem.objects.none()
        return CartItem.objects.filter(cart__user=self.request.user).select_related("product")

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return CartItemUpdateSerializer
        return CartItemSerializer

    @extend_schema(tags=["Cart"], responses={200: CartItemSerializer})
    def patch(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        response_serializer = CartItemSerializer(instance, context={"request": request})
        return Response(response_serializer.data, status=status.HTTP_200_OK)


@extend_schema(tags=["Cart"])
class CartClearView(generics.DestroyAPIView):
    serializer_class = CartSerializer
    permission_classes = [IsCustomer]

    def get_object(self):
        cart, _ = Cart.objects.get_or_create(user=self.request.user)
        return cart

    def perform_destroy(self, instance):
        instance.items.all().delete()
