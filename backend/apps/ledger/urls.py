from rest_framework.routers import DefaultRouter

from .views import AccountingPeriodViewSet, AccountViewSet, JournalEntryViewSet
from .reports import trial_balance
from django.urls import path

router = DefaultRouter()
router.register("accounts", AccountViewSet, basename="ledger-account")
router.register("entries", JournalEntryViewSet, basename="journal-entry")
router.register("periods", AccountingPeriodViewSet, basename="accounting-period")

urlpatterns = router.urls + [path("reports/trial-balance/", trial_balance, name="trial-balance")]
