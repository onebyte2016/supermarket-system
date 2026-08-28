from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Sale, Till, TillSession
from .serializers import SaleSerializer, TillSerializer, TillSessionSerializer


class TillViewSet(viewsets.ModelViewSet):
    queryset = Till.objects.select_related("branch").all()
    serializer_class = TillSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["branch", "is_active"]


class TillSessionViewSet(viewsets.ModelViewSet):
    queryset = TillSession.objects.select_related("till", "branch", "cashier").all()
    serializer_class = TillSessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["branch", "till", "cashier", "is_open"]

    def perform_create(self, serializer):
        serializer.save(cashier=self.request.user)

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        """Cash-up: record the counted closing float and post any variance to the ledger."""
        session = self.get_object()
        closing_float = request.data.get("closing_float")
        session.close(closing_float)
        return Response(TillSessionSerializer(session).data)


class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.select_related("branch", "cashier").prefetch_related("lines", "payments").all()
    serializer_class = SaleSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["branch", "status", "till_session"]

    def perform_create(self, serializer):
        serializer.save(cashier=self.request.user)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """Finalize the sale: deduct stock at average cost and post the ledger entry."""
        sale = self.get_object()
        sale.complete()
        return Response(SaleSerializer(sale).data)
