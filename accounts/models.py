from django.conf import settings
from django.db import models


class Client(models.Model):
    """A property management company that uses Staybook. Every row a user sees belongs to one client."""

    name = models.CharField(max_length=120)
    invoice_prefix = models.CharField(max_length=10, unique=True)
    vat_rate = models.DecimalField(max_digits=5, decimal_places=4, help_text="VAT charged on the commission, e.g. 0.2300")
    last_invoice_number = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name


class Membership(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="membership")
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="members")

    def __str__(self):
        return f"{self.user} at {self.client}"
