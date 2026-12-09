from decimal import Decimal

from django.db import models

from accounts.models import Client
from rentals.models import Owner


class Payout(models.Model):
    """What the client transfers to an owner for one month: the owner's net of every reservation checking out that month."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PAID = "paid", "Paid"

    owner = models.ForeignKey(Owner, on_delete=models.PROTECT, related_name="payouts")
    period = models.DateField(help_text="First day of the month the payout covers")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    paid_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-period", "owner__name"]
        constraints = [models.UniqueConstraint(fields=["owner", "period"], name="one_payout_per_owner_and_month")]

    def __str__(self):
        return f"Payout {self.period:%Y-%m} for {self.owner}"


class Invoice(models.Model):
    """The commission invoice the client sends to an owner for one month."""

    class Status(models.TextChoices):
        UNPAID = "unpaid", "Unpaid"
        PAID = "paid", "Paid"

    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="invoices")
    owner = models.ForeignKey(Owner, on_delete=models.PROTECT, related_name="invoices")
    number = models.CharField(max_length=20, unique=True)
    period = models.DateField(help_text="First day of the month the invoice covers")
    issued_on = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.UNPAID)

    class Meta:
        ordering = ["-issued_on", "-number"]

    def __str__(self):
        return self.number

    @property
    def total_excl_vat(self) -> Decimal:
        return sum((line.amount_excl_vat for line in self.lines.all()), Decimal("0.00"))

    @property
    def total_vat(self) -> Decimal:
        return sum((line.vat_amount for line in self.lines.all()), Decimal("0.00"))

    @property
    def total_incl_vat(self) -> Decimal:
        return self.total_excl_vat + self.total_vat


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    description = models.CharField(max_length=200)
    amount_excl_vat = models.DecimalField(max_digits=10, decimal_places=2)
    vat_rate = models.DecimalField(max_digits=5, decimal_places=4)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.description

    @property
    def vat_amount(self) -> Decimal:
        return Decimal(str(round(float(self.amount_excl_vat) * float(self.vat_rate), 2)))

    @property
    def amount_incl_vat(self) -> Decimal:
        return self.amount_excl_vat + self.vat_amount
