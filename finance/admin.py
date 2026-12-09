from django.contrib import admin

from finance.models import Invoice, InvoiceLine, Payout


@admin.register(Payout)
class PayoutAdmin(admin.ModelAdmin):
    list_display = ("owner", "period", "amount", "status", "paid_on")
    list_filter = ("status", "owner__client")
    list_select_related = ("owner",)


class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("number", "owner", "client", "period", "issued_on", "status")
    list_filter = ("status", "client")
    list_select_related = ("owner", "client")
    inlines = [InvoiceLineInline]
