from django.urls import path
from .views import (
    WishlistListCreateView,
    WishlistRetrieveDestroyView,
    WishlistCheckView,
)

urlpatterns = [
    path("", WishlistListCreateView.as_view(), name="wishlist-list-create"),
    path("check/<int:product_id>/", WishlistCheckView.as_view(), name="wishlist-check"),
    path("<uuid:pk>/", WishlistRetrieveDestroyView.as_view(), name="wishlist-detail-delete"),
]
