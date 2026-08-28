from django.db import models


class Supplier(models.Model):
    name = models.CharField(max_length=200)
    contact_name = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    email = models.EmailField(blank=True)
    lead_time_days = models.PositiveIntegerField(default=3)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class PurchaseOrder(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        SUBMITTED = "SUBMITTED", "Submitted"
        APPROVED = "APPROVED", "Approved"
        RECEIVED = "RECEIVED", "Fully Received"
        CANCELLED = "CANCELLED", "Cancelled"

    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="purchase_orders")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="purchase_orders")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"PO-{self.id} {self.supplier.name} -> {self.branch.code}"


class PurchaseOrderLine(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey("inventory.Item", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=4)


class GoodsReceipt(models.Model):
    purchase_order = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name="receipts")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="goods_receipts")
    received_at = models.DateTimeField(auto_now_add=True)
    received_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL)
    posted = models.BooleanField(default=False)

    def __str__(self):
        return f"GRN-{self.id} for PO-{self.purchase_order_id}"

    def process(self):
        """Increase stock (weighted-average cost) and post the AP/inventory ledger entry."""
        if self.posted:
            return
        from apps.inventory.models import StockLevel
        for line in self.lines.all():
            level, _ = StockLevel.objects.get_or_create(
                branch=self.branch, item=line.item, defaults={"average_cost": line.unit_cost}
            )
            level.receive(line.quantity, line.unit_cost)

        if self.lines.exists():
            from apps.ledger.posting_engine import post_goods_receipt
            post_goods_receipt(self)

        self.posted = True
        self.save(update_fields=["posted"])
        self.purchase_order.status = PurchaseOrder.Status.RECEIVED
        self.purchase_order.save(update_fields=["status"])


class GoodsReceiptLine(models.Model):
    receipt = models.ForeignKey(GoodsReceipt, on_delete=models.CASCADE, related_name="lines")
    item = models.ForeignKey("inventory.Item", on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=12, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=4)


class SupplierPayment(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name="payments")
    branch = models.ForeignKey("branches.Branch", on_delete=models.PROTECT, related_name="supplier_payments")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    source_account_code = models.CharField(
        max_length=10, default="1010", help_text="Base code of the paying account, e.g. 1010 (cash) or 1020 (bank)"
    )
    paid_at = models.DateTimeField(auto_now_add=True)
    posted = models.BooleanField(default=False)

    def process(self):
        if self.posted:
            return
        from apps.ledger.posting_engine import post_supplier_payment
        post_supplier_payment(self)
        self.posted = True
        self.save(update_fields=["posted"])
