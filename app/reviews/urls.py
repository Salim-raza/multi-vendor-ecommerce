from django.urls import path
from .views import (
    ReviewCreateView,
    ProductReviewListView,
    MyReviewListView,
    ReviewDetailView,
)

urlpatterns = [
    path("", ReviewCreateView.as_view(), name="review-create"),
    path("product/<int:product_id>/", ProductReviewListView.as_view(), name="review-product-list"),
    path("my-reviews/", MyReviewListView.as_view(), name="review-my-list"),
    path("<uuid:pk>/", ReviewDetailView.as_view(), name="review-detail"),
]
