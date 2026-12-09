from django.contrib import admin

from rentals.models import Owner, Property, Reservation


@admin.register(Owner)
class OwnerAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "client")
    list_filter = ("client",)


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "owner", "client", "commission_rate", "cleaning_fee")
    list_filter = ("client", "city")
    list_select_related = ("owner", "client")


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ("guest_name", "rental_property", "check_in", "check_out", "total_amount", "status", "channel")
    list_filter = ("status", "channel", "rental_property__client")
    list_select_related = ("rental_property",)
    date_hierarchy = "check_in"
