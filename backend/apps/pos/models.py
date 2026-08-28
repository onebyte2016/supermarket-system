from django.db import models


class Till(models.Model):
    branch = models.ForeignKey("branches.Branch", on_delete=models.CASCADE, related_name="tills")
    name = models.CharField(max_length=40, help_text="e.g. 'Till 1'")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.branch.code} - {self.name}"


class TillSession(models.Model):
    """One cashier's shift on a till: opening float -> sales -> cash-up."""

    till = models.ForeignKey(Till, on_delete=models.PROTECT, related_name="sessions")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="till_sessions")
    cashier = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="till_sessions")
    opening_float = models.DecimalField(max_digits=12, decimal_places=2)
    closing_float = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)
    is_open = models.BooleanField(default=True)
    variance_posted = models.BooleanField(default=False)

    def __str__(self):
        return f"Session #{self.id} — {self.till} — {self.cashier}"

    @property
    def expected_float(self):
        cash_sales = self.sales.filter(payments__tender_type="CASH").aggregate(
            total=models.Sum("payments__amount")
        )["total"] or 0
        return self.opening_float + cash_sales

    def close(self, closing_float):
        from django.utils import timezone
        self.closing_float = closing_float
        self.closed_at = timezone.now()
        self.is_open = False
        self.save(update_fields=["closing_float", "closed_at", "is_open"])

        if not self.variance_posted:
            from apps.ledger.posting_engine import post_till_variance
            post_till_variance(self)
            self.variance_posted = True
            self.save(update_fields=["variance_posted"])


class Sale(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        COMPLETED = "COMPLETED", "Completed"
        VOIDED = "VOIDED", "Voided"

    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="sales")
    till_session = models.ForeignKey(TillSession, on_delete=models.PROTECT, related_name="sales")
    cashier = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="sales")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    posted = models.BooleanField(default=False)

    def __str__(self):
        return f"Sale #{self.id} @ {self.branch.code}"

    @property
    def total_amount(self):
        return sum((l.quantity * l.unit_price for l in self.lines.all()), 0)

    def complete(self):
        """Deduct stock at weighted-average cost, then post the ledger entry."""
        from django.utils import timezone
        from apps.inventory.models import StockLevel

        if self.status == Sale.Status.COMPLETED:
            return

        for line in self.lines.all():
            level, _ = StockLevel.objects.get_or_create(
                branch=self.branch, item=line.item, defaults={"average_cost": 0}
            )
            line.unit_cost = level.average_cost
            line.save(update_fields=["unit_cost"])
            level.deduct(line.quantity)

        self.status = Sale.Status.COMPLETED
        self.completed_at = timezone.now()
        self.save(update_fields=["status", "completed_at"])

        if not self.posted:
            from apps.ledger.posting_engine import post_sale
            post_sale(self)
            self.posted = True
            self.save(update_fields=["posted"])


class SaleLine(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey("inventory.Item", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Selling price charged")
    unit_cost = models.DecimalField(
        max_digits=10, decimal_places=4, default=0, help_text="Captured at sale-completion time from StockLevel.average_cost"
    )
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)


class Payment(models.Model):
    class Tender(models.TextChoices):
        CASH = "CASH", "Cash"
        CARD = "CARD", "Card"
        MOBILE = "MOBILE", "Mobile Money / Bank Transfer"

    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name="payments")
    tender_type = models.CharField(max_length=16, choices=Tender.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
