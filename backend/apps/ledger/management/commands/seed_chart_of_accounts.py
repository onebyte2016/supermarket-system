from django.core.management.base import BaseCommand
from django.db import transaction

from apps.branches.models import Branch
from apps.ledger.models import Account

# Consolidated (head-office) accounts. Branch-level accounts are created
# per branch with these as their `parent`, so the group rolls up cleanly.
CONSOLIDATED_ACCOUNTS = [
    ("1010", "Cash on Hand", Account.Type.ASSET),
    ("1020", "Card Clearing", Account.Type.ASSET),
    ("1030", "Mobile Money Clearing", Account.Type.ASSET),
    ("1200", "Inventory", Account.Type.ASSET),
    ("2000", "Accounts Payable", Account.Type.LIABILITY),
    ("3000", "Owner's Equity", Account.Type.EQUITY),
    ("4000", "Sales Revenue", Account.Type.REVENUE),
    ("4900", "Other Income (Till Overages)", Account.Type.REVENUE),
    ("5000", "Cost of Goods Sold", Account.Type.EXPENSE),
    ("5100", "Wastage & Shrinkage Expense", Account.Type.EXPENSE),
    ("5200", "Till Shortage Expense", Account.Type.EXPENSE),
]


class Command(BaseCommand):
    help = "Seed the consolidated chart of accounts and a branch-scoped copy for every existing branch."

    @transaction.atomic
    def handle(self, *args, **options):
        parents = {}
        for code, name, type_ in CONSOLIDATED_ACCOUNTS:
            account, created = Account.objects.get_or_create(
                code=code, branch=None, defaults={"name": name, "type": type_, "base_code": code}
            )
            parents[code] = account
            self.stdout.write(f"{'Created' if created else 'Exists'}: {account}")

        for branch in Branch.objects.all():
            for code, name, type_ in CONSOLIDATED_ACCOUNTS:
                branch_code = f"{code}-{branch.code}"
                account, created = Account.objects.get_or_create(
                    code=branch_code, branch=branch,
                    defaults={"name": f"{name} ({branch.code})", "type": type_, "parent": parents[code], "base_code": code},
                )
                self.stdout.write(f"{'Created' if created else 'Exists'}: {account}")

        self.stdout.write(self.style.SUCCESS("Chart of accounts seeded."))
