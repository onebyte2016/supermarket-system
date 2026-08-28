from django.contrib import admin

from .models import Payment, Sale, SaleLine, Till, TillSession


@admin.register(Till)
class TillAdmin(admin.ModelAdmin):
    list_display = ["name", "branch", "is_active"]


@admin.register(TillSession)
class TillSessionAdmin(admin.ModelAdmin):
    list_display = ["id", "till", "cashier", "opening_float", "closing_float", "is_open", "opened_at"]
    list_filter = ["branch", "is_open"]


class SaleLineInline(admin.TabularInline):
    model = SaleLine
    extra = 0


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ["id", "branch", "cashier", "status", "created_at", "posted"]
    list_filter = ["branch", "status"]
    inlines = [SaleLineInline, PaymentInline]
