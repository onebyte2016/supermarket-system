from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom user with a role and an optional home branch.
    Role drives what a user can see/do:
      - CASHIER: tills at their branch only
      - BRANCH_MANAGER: full branch operations, approves discounts/voids
      - REGIONAL_MANAGER: read access across a set of branches
      - HQ_FINANCE: full ledger + consolidated reporting access
      - HQ_ADMIN: full system access
    """

    class Role(models.TextChoices):
        CASHIER = "CASHIER", "Cashier"
        BRANCH_MANAGER = "BRANCH_MANAGER", "Branch Manager"
        REGIONAL_MANAGER = "REGIONAL_MANAGER", "Regional Manager"
        HQ_FINANCE = "HQ_FINANCE", "HQ Finance"
        HQ_ADMIN = "HQ_ADMIN", "HQ Admin"

    role = models.CharField(max_length=32, choices=Role.choices, default=Role.CASHIER)
    branch = models.ForeignKey(
        "branches.Branch",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="staff",
        help_text="Home branch for cashiers/branch managers. Null for HQ roles.",
    )

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role})"
