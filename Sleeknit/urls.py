from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include([
        path('accounts/', include('app.accounts.urls')),
        path('products/', include('app.product.urls')),
        path('wishlist/', include('app.wishlist.urls')),
        path('cart/', include('app.cart.urls')),
        path('orders/', include('app.orders.urls')),
        path('reviews/', include('app.reviews.urls')),
        path('stores/', include('app.stores.urls')),
    ])),
    path('api/v1/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/v1/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
]

if settings.DEBUG:
    urlpatterns = [
        path('__debug__/', include("debug_toolbar.urls")),
    ] + urlpatterns