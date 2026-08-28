from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/accounts/", include("apps.accounts.urls")),
    path("api/branches/", include("apps.branches.urls")),
    path("api/inventory/", include("apps.inventory.urls")),
    path("api/purchasing/", include("apps.purchasing.urls")),
    path("api/pos/", include("apps.pos.urls")),
    path("api/ledger/", include("apps.ledger.urls")),
]
