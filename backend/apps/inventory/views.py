from rest_framework import permissions, viewsets

from .models import Batch, Category, Item, StockLevel, StockMovement, StockTransfer
from .serializers import (
    BatchSerializer, CategorySerializer, ItemSerializer, StockLevelSerializer,
    StockMovementSerializer, StockTransferSerializer,
)
from rest_framework.decorators import action
from rest_framework.response import Response


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]


class ItemViewSet(viewsets.ModelViewSet):
    queryset = Item.objects.select_related("category").all()
    serializer_class = ItemSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["category", "is_perishable", "is_active"]
    search_fields = ["sku", "name", "barcode"]


class StockLevelViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockLevel.objects.select_related("item", "branch").all()
    serializer_class = StockLevelSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["branch", "item"]


class BatchViewSet(viewsets.ModelViewSet):
    queryset = Batch.objects.select_related("item", "branch").all()
    serializer_class = BatchSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["branch", "item"]


class StockMovementViewSet(viewsets.ModelViewSet):
    queryset = StockMovement.objects.select_related("item", "branch").all()
    serializer_class = StockMovementSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["branch", "item", "type"]


class StockTransferViewSet(viewsets.ModelViewSet):
    queryset = StockTransfer.objects.select_related("from_branch", "to_branch").prefetch_related("lines").all()
    serializer_class = StockTransferSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["from_branch", "to_branch", "posted"]

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        """Move stock and post the ledger entry for this transfer."""
        transfer = self.get_object()
        transfer.process()
        return Response(StockTransferSerializer(transfer).data)
