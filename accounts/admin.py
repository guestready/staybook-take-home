from django.contrib import admin

from accounts.models import Client, Membership


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ("name", "invoice_prefix", "vat_rate", "last_invoice_number")


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "client")
    list_select_related = ("user", "client")
