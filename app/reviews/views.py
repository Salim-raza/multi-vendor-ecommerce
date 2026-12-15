from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from app.accounts.permission import IsCustomer
from app.product.models import Product
from .models import Review
from .serializers import (
    PublicReviewSerializer,
    ReviewSerializer,
    ReviewCreateSerializer,
    ReviewUpdateSerializer,
)


class ReviewPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = "page_size"
    max_page_size = 50


@extend_schema(tags=["Reviews"])
class ReviewCreateView(generics.CreateAPIView):
    serializer_class = ReviewCreateSerializer
    permission_classes = [IsCustomer]

    @extend_schema(
        tags=["Reviews"],
        request=ReviewCreateSerializer,
        responses={201: ReviewSerializer},
    )
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = serializer.save()
        response_serializer = ReviewSerializer(review, context={"request": request})
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)


@extend_schema(tags=["Reviews"])
class ProductReviewListView(generics.ListAPIView):
    serializer_class = PublicReviewSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    pagination_class = ReviewPagination

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Review.objects.none()
        product = get_object_or_404(Product, pk=self.kwargs["product_id"])
        return Review.objects.filter(product=product).select_related("user")


@extend_schema(tags=["Reviews"])
class MyReviewListView(generics.ListAPIView):
    serializer_class = ReviewSerializer
    permission_classes = [IsCustomer]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Review.objects.none()
        return Review.objects.filter(user=self.request.user).select_related("user", "product")


@extend_schema(tags=["Reviews"])
class ReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "delete", "options", "head"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Review.objects.none()
        user = self.request.user
        if self.request.method == "DELETE" and user.is_staff:
            return Review.objects.select_related("user", "product")
        return Review.objects.filter(user=user).select_related("user", "product")

    def get_serializer_class(self):
        if self.request.method == "PATCH":
            return ReviewUpdateSerializer
        return ReviewSerializer

    @extend_schema(tags=["Reviews"], responses={200: ReviewSerializer})
    def patch(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        review = serializer.save()
        response_serializer = ReviewSerializer(review, context={"request": request})
        return Response(response_serializer.data, status=status.HTTP_200_OK)
