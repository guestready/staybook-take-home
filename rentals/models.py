from decimal import ROUND_HALF_UP, Decimal

from django.db import models

from accounts.models import Client

CENT = Decimal("0.01")


class Owner(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="owners")
    name = models.CharField(max_length=120)
    email = models.EmailField()

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Property(models.Model):
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="properties")
    owner = models.ForeignKey(Owner, on_delete=models.PROTECT, related_name="properties")
    name = models.CharField(max_length=120)
    city = models.CharField(max_length=80)
    commission_rate = models.DecimalField(
        max_digits=5, decimal_places=4, help_text="Share of the accommodation amount kept by the client, e.g. 0.2000"
    )
    cleaning_fee = models.DecimalField(max_digits=8, decimal_places=2, help_text="Charged to the guest, kept by the client")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "properties"

    def __str__(self):
        return self.name


class ReservationQuerySet(models.QuerySet):
    def active(self):
        return self.exclude(status=Reservation.Status.CANCELLED)

    def checking_out_between(self, start, end):
        """Reservations whose check-out falls in [start, end): payouts and invoices count a reservation in its check-out month."""
        return self.filter(check_out__gte=start, check_out__lt=end)


class Reservation(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    class Channel(models.TextChoices):
        AIRBNB = "airbnb", "Airbnb"
        BOOKING = "booking", "Booking.com"
        DIRECT = "direct", "Direct"

    rental_property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name="reservations")
    guest_name = models.CharField(max_length=120)
    check_in = models.DateField()
    check_out = models.DateField()
    total_amount = models.DecimalField(
        max_digits=10, decimal_places=2, help_text="What the guest paid, cleaning fee included"
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.CONFIRMED)
    channel = models.CharField(max_length=20, choices=Channel.choices)

    objects = ReservationQuerySet.as_manager()

    class Meta:
        ordering = ["-check_in"]
        constraints = [
            models.CheckConstraint(condition=models.Q(check_out__gt=models.F("check_in")), name="check_out_after_check_in"),
        ]

    def __str__(self):
        return f"{self.guest_name}, {self.rental_property} ({self.check_in} to {self.check_out})"

    @property
    def nights(self) -> int:
        return (self.check_out - self.check_in).days

    @property
    def accommodation_amount(self) -> Decimal:
        return self.total_amount - self.rental_property.cleaning_fee

    @property
    def commission(self) -> Decimal:
        return (self.accommodation_amount * self.rental_property.commission_rate).quantize(CENT, ROUND_HALF_UP)

    @property
    def owner_net(self) -> Decimal:
        return self.accommodation_amount - self.commission
