from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Account, AccountingPeriod, JournalEntry
from .serializers import AccountingPeriodSerializer, AccountSerializer, JournalEntrySerializer


class AccountViewSet(viewsets.ModelViewSet):
    queryset = Account.objects.select_related("branch", "parent").all()
    serializer_class = AccountSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["type", "branch", "is_active"]


class JournalEntryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Journal entries are created only by the posting engine (via business events),
    never directly through the API — this endpoint is read-only plus a reverse action.
    """
    queryset = JournalEntry.objects.prefetch_related("lines__account").select_related("branch").all()
    serializer_class = JournalEntrySerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ["source_type", "branch", "period"]

    @action(detail=True, methods=["post"])
    def reverse(self, request, pk=None):
        entry = self.get_object()
        reason = request.data.get("reason", "")
        reversal = entry.reverse(reason=reason, user=request.user)
        return Response(JournalEntrySerializer(reversal).data, status=status.HTTP_201_CREATED)


class AccountingPeriodViewSet(viewsets.ModelViewSet):
    queryset = AccountingPeriod.objects.all()
    serializer_class = AccountingPeriodSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=True, methods=["post"])
    def close(self, request, pk=None):
        period = self.get_object()
        period.is_closed = True
        from django.utils import timezone
        period.closed_at = timezone.now()
        period.save(update_fields=["is_closed", "closed_at"])
        return Response(AccountingPeriodSerializer(period).data)
