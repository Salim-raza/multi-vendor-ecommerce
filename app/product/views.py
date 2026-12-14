from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.filters import SearchFilter
from rest_framework.response import Response
from app.accounts.permission import IsVendor
from app.stores.models import Store
from rest_framework import generics, status
from django.db.models import Avg, Count, Q
from .models import Product
from .serializers import (
    ProductSerializer,
    ProductUpdateSerializer,
    ProductDetailSerializer,
)


@extend_schema(
    tags=["Products"],
    summary="Get all products",
    description="Retrieve a list of all products.",
)
class ProductListView(generics.ListAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    authentication_classes = []



@extend_schema(tags=["Products"])
class ProductCreateView(generics.CreateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsVendor]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def create(self, request, *args, **kwargs):
        store = Store.objects.filter(vendor=request.user).first()
        if store is None:
            return Response(
                {"error": "Please create your store before uploading products."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        requested_store = request.data.get("store") or request.data.get("store_id")
        if requested_store is not None and str(requested_store) != str(store.id):
            return Response(
                {"error": "You can only add products to your own store."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, store=store)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


@extend_schema(tags=["Products"])
class ProductRetrieveView(generics.RetrieveAPIView):
    queryset = (
        Product.objects.select_related("user", "category", "store")
        .prefetch_related("sizes")
        .annotate(
            average_rating=Avg("reviews__rating"),
            total_reviews=Count("reviews", distinct=True),
            rating_5=Count("reviews", filter=Q(reviews__rating=5), distinct=True),
            rating_4=Count("reviews", filter=Q(reviews__rating=4), distinct=True),
            rating_3=Count("reviews", filter=Q(reviews__rating=3), distinct=True),
            rating_2=Count("reviews", filter=Q(reviews__rating=2), distinct=True),
            rating_1=Count("reviews", filter=Q(reviews__rating=1), distinct=True),
        )
    )
    serializer_class = ProductDetailSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    lookup_field = "slug"


@extend_schema(tags=["Products"])
class ProductUpdateView(generics.UpdateAPIView):
    serializer_class = ProductUpdateSerializer
    permission_classes = [IsVendor]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    lookup_field = "slug"
    http_method_names = ["patch", "options", "head"]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Product.objects.none()
        return Product.objects.filter(user=self.request.user, store__vendor=self.request.user)

    def patch(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return self.partial_update(request, *args, **kwargs)

    def perform_update(self, serializer):
        old_image = serializer.instance.image
        old_image_name = old_image.name if old_image else None
        storage = old_image.storage if old_image else None
        instance = serializer.save()
        if (
            "image" in serializer.validated_data
            and old_image_name
            and old_image_name != (instance.image.name if instance.image else None)
        ):
            storage.delete(old_image_name)


@extend_schema(tags=["Products"])
class ProductDeleteView(generics.DestroyAPIView):
    serializer_class = ProductSerializer
    permission_classes = [IsVendor]
    lookup_field = "slug"

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Product.objects.none()
        return Product.objects.filter(user=self.request.user, store__vendor=self.request.user)


@extend_schema(tags=["Products"])
class ProductSearchAPIView(generics.ListAPIView):
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    filter_backends = [SearchFilter]
    search_fields = ["product_name", "description", "category__name"]

    def get_queryset(self):
        search = self.request.query_params.get("search", "").strip()
        if not search:
            return Product.objects.none()
        return Product.objects.all()

