from django.contrib import admin

from .models import Batch, Category, Item, StockLevel, StockMovement, StockTransfer, StockTransferLine


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name"]


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ["sku", "name", "category", "unit", "is_perishable", "default_price", "is_active"]
    search_fields = ["sku", "name", "barcode"]
    list_filter = ["category", "is_perishable", "is_active"]


@admin.register(StockLevel)
class StockLevelAdmin(admin.ModelAdmin):
    list_display = ["item", "branch", "quantity", "average_cost"]
    list_filter = ["branch"]


@admin.register(Batch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ["item", "branch", "batch_number", "quantity", "expiry_date"]
    list_filter = ["branch"]


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ["item", "branch", "type", "quantity", "reason", "created_at", "posted"]
    list_filter = ["type", "branch", "posted"]


class StockTransferLineInline(admin.TabularInline):
    model = StockTransferLine
    extra = 0


@admin.register(StockTransfer)
class StockTransferAdmin(admin.ModelAdmin):
    list_display = ["id", "from_branch", "to_branch", "transferred_at", "posted"]
    list_filter = ["from_branch", "to_branch", "posted"]
    inlines = [StockTransferLineInline]
