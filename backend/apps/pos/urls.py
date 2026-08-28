from rest_framework.routers import DefaultRouter

from .views import SaleViewSet, TillSessionViewSet, TillViewSet

router = DefaultRouter()
router.register("tills", TillViewSet, basename="till")
router.register("sessions", TillSessionViewSet, basename="till-session")
router.register("sales", SaleViewSet, basename="sale")

urlpatterns = router.urls
