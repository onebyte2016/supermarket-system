from django.contrib import admin

from .models import Account, AccountingPeriod, JournalEntry, JournalLine


class JournalLineInline(admin.TabularInline):
    model = JournalLine
    extra = 0


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ["code", "base_code", "name", "type", "branch", "is_active"]
    list_filter = ["type", "branch", "is_active"]
    search_fields = ["code", "base_code", "name"]


@admin.register(AccountingPeriod)
class AccountingPeriodAdmin(admin.ModelAdmin):
    list_display = ["name", "start_date", "end_date", "is_closed"]


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ["id", "date", "source_type", "reference", "branch", "created_at"]
    list_filter = ["source_type", "branch"]
    search_fields = ["reference", "description"]
    inlines = [JournalLineInline]
