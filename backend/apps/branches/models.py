from django.db import models


class Branch(models.Model):
    """
    A physical location: either a retail store or a central/distribution warehouse.
    Every inventory position and every ledger sub-account is scoped to a Branch.
    """

    code = models.CharField(max_length=10, unique=True, help_text="Short code, e.g. LAG-01")
    name = models.CharField(max_length=120)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=120, blank=True)
    region = models.CharField(max_length=120, blank=True, help_text="Grouping for regional managers/reporting")
    is_warehouse = models.BooleanField(default=False, help_text="True for a central distribution warehouse, not a retail store")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} — {self.name}"
