from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import GoodsReceipt, PurchaseOrder, Supplier, SupplierPayment
from .serializers import (
    GoodsReceiptSerializer, PurchaseOrderSerializer, SupplierPaymentSerializer, SupplierSerializer,
)


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    permission_classes = [permissions.IsAuthenticated]


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    queryset = PurchaseOrder.objects.select_related("supplier", "branch").prefetch_related("lines").all()
    serializer_class = PurchaseOrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["branch", "supplier", "status"]


class GoodsReceiptViewSet(viewsets.ModelViewSet):
    queryset = GoodsReceipt.objects.select_related("purchase_order", "branch").prefetch_related("lines").all()
    serializer_class = GoodsReceiptSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["branch", "purchase_order", "posted"]

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        """Apply stock receipt and post the ledger entry (inventory + accounts payable)."""
        receipt = self.get_object()
        receipt.process()
        return Response(GoodsReceiptSerializer(receipt).data)


class SupplierPaymentViewSet(viewsets.ModelViewSet):
    queryset = SupplierPayment.objects.select_related("supplier", "branch").all()
    serializer_class = SupplierPaymentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["branch", "supplier", "posted"]

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        payment = self.get_object()
        payment.process()
        return Response(SupplierPaymentSerializer(payment).data)
