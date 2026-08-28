from rest_framework.routers import DefaultRouter

from .views import (
    BatchViewSet, CategoryViewSet, ItemViewSet, StockLevelViewSet,
    StockMovementViewSet, StockTransferViewSet,
)

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("items", ItemViewSet, basename="item")
router.register("stock-levels", StockLevelViewSet, basename="stock-level")
router.register("batches", BatchViewSet, basename="batch")
router.register("movements", StockMovementViewSet, basename="stock-movement")
router.register("transfers", StockTransferViewSet, basename="stock-transfer")

urlpatterns = router.urls
