from django.core.exceptions import ValidationError
from django.db import models, transaction


class Account(models.Model):
    """
    Chart of accounts. Head-office (consolidated) accounts have branch=None.
    Branch-level accounts (e.g. each branch's own cash/till account) are
    scoped with `branch` set, and roll up into a consolidated parent account
    for group reporting.
    """

    class Type(models.TextChoices):
        ASSET = "ASSET", "Asset"
        LIABILITY = "LIABILITY", "Liability"
        EQUITY = "EQUITY", "Equity"
        REVENUE = "REVENUE", "Revenue"
        EXPENSE = "EXPENSE", "Expense"

    code = models.CharField(max_length=20, unique=True, help_text="Globally unique, e.g. '1010' (consolidated) or '1010-LAG01' (branch)")
    base_code = models.CharField(
        max_length=20, help_text="Canonical account number shared across branches, e.g. '1010' for every branch's Cash on Hand"
    )
    name = models.CharField(max_length=120)
    type = models.CharField(max_length=16, choices=Type.choices)
    branch = models.ForeignKey(
        "branches.Branch", null=True, blank=True, on_delete=models.PROTECT, related_name="accounts"
    )
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="children",
        help_text="Consolidated parent account this rolls up into, if this is a branch-level account",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["code"]
        indexes = [models.Index(fields=["base_code", "branch"])]

    def __str__(self):
        return f"{self.code} {self.name}"

    @property
    def balance(self):
        """Signed balance: debit-normal accounts (asset/expense) are positive on debit."""
        agg = self.lines.aggregate(debit=models.Sum("debit"), credit=models.Sum("credit"))
        debit = agg["debit"] or 0
        credit = agg["credit"] or 0
        if self.type in (Account.Type.ASSET, Account.Type.EXPENSE):
            return debit - credit
        return credit - debit


class AccountingPeriod(models.Model):
    """A monthly (or custom) accounting period that can be locked after close."""

    name = models.CharField(max_length=40, unique=True)  # e.g. "2026-08"
    start_date = models.DateField()
    end_date = models.DateField()
    is_closed = models.BooleanField(default=False)
    closed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.name


class JournalEntry(models.Model):
    """
    A single accounting event, made up of balanced JournalLines.
    Once posted, an entry is immutable — corrections happen via a reversing
    entry (see `reverse()`), never by editing existing lines.
    """

    class SourceType(models.TextChoices):
        SALE = "SALE", "POS Sale"
        GOODS_RECEIPT = "GOODS_RECEIPT", "Goods Receipt"
        STOCK_TRANSFER = "STOCK_TRANSFER", "Inter-Branch Stock Transfer"
        WASTAGE = "WASTAGE", "Wastage / Shrinkage"
        TILL_VARIANCE = "TILL_VARIANCE", "Till Cash Variance"
        SUPPLIER_PAYMENT = "SUPPLIER_PAYMENT", "Supplier Payment"
        MANUAL = "MANUAL", "Manual Adjustment"
        REVERSAL = "REVERSAL", "Reversal"

    date = models.DateField()
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="journal_entries")
    period = models.ForeignKey(AccountingPeriod, on_delete=models.PROTECT, related_name="entries", null=True, blank=True)
    source_type = models.CharField(max_length=32, choices=SourceType.choices)
    reference = models.CharField(max_length=64, help_text="e.g. Sale #, GRN #, Transfer #")
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL)
    reversed_by = models.OneToOneField(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="reverses"
    )

    class Meta:
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.source_type} {self.reference} ({self.date})"

    def clean(self):
        if self.period and self.period.is_closed:
            raise ValidationError("Cannot post into a closed accounting period.")

    @transaction.atomic
    def reverse(self, *, reason: str, user=None):
        """Create a reversing entry that flips every debit/credit — the immutable-correction pattern."""
        if self.reversed_by_id:
            raise ValidationError("This entry has already been reversed.")
        reversal = JournalEntry.objects.create(
            date=self.date,
            branch=self.branch,
            period=self.period,
            source_type=JournalEntry.SourceType.REVERSAL,
            reference=f"REV-{self.reference}",
            description=f"Reversal of entry #{self.id}: {reason}",
            created_by=user,
        )
        for line in self.lines.all():
            JournalLine.objects.create(
                entry=reversal, account=line.account, debit=line.credit, credit=line.debit,
            )
        self.reversed_by = reversal
        self.save(update_fields=["reversed_by"])
        return reversal


class JournalLine(models.Model):
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="lines")
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="lines")
    debit = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    def __str__(self):
        return f"{self.account.code} D{self.debit} C{self.credit}"

    def clean(self):
        if self.debit and self.credit:
            raise ValidationError("A journal line cannot have both a debit and a credit amount.")
        if not self.debit and not self.credit:
            raise ValidationError("A journal line must have either a debit or a credit amount.")
