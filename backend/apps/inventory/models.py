from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=120, unique=True)

    class Meta:
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Item(models.Model):
    class Unit(models.TextChoices):
        EACH = "EACH", "Each"
        KG = "KG", "Kilogram"
        G = "G", "Gram"
        L = "L", "Litre"
        PACK = "PACK", "Pack"

    sku = models.CharField(max_length=40, unique=True)
    barcode = models.CharField(max_length=64, blank=True, db_index=True)
    name = models.CharField(max_length=200)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="items")
    unit = models.CharField(max_length=8, choices=Unit.choices, default=Unit.EACH)
    is_perishable = models.BooleanField(default=False)
    reorder_point = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    default_price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.sku} — {self.name}"


class StockLevel(models.Model):
    """Current quantity and weighted-average cost of an item at a specific branch."""

    branch = models.ForeignKey("branches.Branch", on_delete=models.CASCADE, related_name="stock_levels")
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="stock_levels")
    quantity = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    average_cost = models.DecimalField(max_digits=10, decimal_places=4, default=0)

    class Meta:
        unique_together = ["branch", "item"]

    def __str__(self):
        return f"{self.item.sku} @ {self.branch.code}: {self.quantity}"

    def receive(self, quantity, unit_cost):
        """Update weighted-average cost when new stock is received."""
        existing_value = self.quantity * self.average_cost
        incoming_value = quantity * unit_cost
        new_quantity = self.quantity + quantity
        self.average_cost = (existing_value + incoming_value) / new_quantity if new_quantity else 0
        self.quantity = new_quantity
        self.save(update_fields=["quantity", "average_cost"])

    def deduct(self, quantity):
        self.quantity = self.quantity - quantity
        self.save(update_fields=["quantity"])


class Batch(models.Model):
    """Batch/lot tracking for perishables, so expiry can be surfaced per lot."""

    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name="batches")
    branch = models.ForeignKey("branches.Branch", on_delete=models.CASCADE, related_name="batches")
    batch_number = models.CharField(max_length=64)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=4)
    expiry_date = models.DateField(null=True, blank=True)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["expiry_date"]

    def __str__(self):
        return f"{self.item.sku} batch {self.batch_number} @ {self.branch.code}"


class StockTransfer(models.Model):
    """An inter-branch stock transfer, e.g. central warehouse -> retail branch."""

    from_branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="transfers_out")
    to_branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="transfers_in")
    transferred_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL)
    posted = models.BooleanField(default=False)

    def __str__(self):
        return f"Transfer #{self.id}: {self.from_branch.code} -> {self.to_branch.code}"

    def process(self):
        """Move stock and post the ledger entry. Call once, after all lines are attached."""
        if self.posted:
            return
        for line in self.lines.all():
            source_level, _ = StockLevel.objects.get_or_create(
                branch=self.from_branch, item=line.item, defaults={"average_cost": line.unit_cost}
            )
            source_level.deduct(line.quantity)

            dest_level, _ = StockLevel.objects.get_or_create(
                branch=self.to_branch, item=line.item, defaults={"average_cost": line.unit_cost}
            )
            dest_level.receive(line.quantity, line.unit_cost)

        if self.lines.exists():
            from apps.ledger.posting_engine import post_stock_transfer
            post_stock_transfer(self)

        self.posted = True
        self.save(update_fields=["posted"])


class StockTransferLine(models.Model):
    transfer = models.ForeignKey(StockTransfer, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey(Item, on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=4)


class StockMovement(models.Model):
    """
    An audit-trail record of every stock change that is NOT a POS sale
    (sales are recorded on SaleLine). Wastage movements trigger a ledger
    posting via the posting engine.
    """

    class Type(models.TextChoices):
        ADJUSTMENT = "ADJUSTMENT", "Manual Adjustment"
        WASTAGE = "WASTAGE", "Wastage / Shrinkage"
        STOCK_TAKE = "STOCK_TAKE", "Stock Take Variance"

    branch = models.ForeignKey("branches.Branch", on_delete=models.CASCADE, related_name="stock_movements")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="movements")
    type = models.CharField(max_length=16, choices=Type.choices)
    quantity = models.DecimalField(max_digits=12, decimal_places=3, help_text="Positive = stock reduced")
    unit_cost = models.DecimalField(max_digits=10, decimal_places=4)
    reason = models.CharField(max_length=120, blank=True, help_text="e.g. 'Spoilage', 'Breakage', 'Theft'")
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL)
    posted = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.type} {self.item.sku} @ {self.branch.code}: {self.quantity}"
