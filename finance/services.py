from datetime import date
from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.utils.formats import date_format

from accounts.models import Client
from finance.models import Invoice, InvoiceLine, Payout
from rentals.dates import month_start, next_month
from rentals.models import Owner, Reservation


def payout_amount(owner: Owner, period: date) -> Decimal:
    reservations = (
        Reservation.objects.filter(rental_property__owner=owner)
        .checking_out_between(month_start(period), next_month(period))
        .select_related("rental_property")
    )
    return sum((reservation.owner_net for reservation in reservations), Decimal("0.00"))


def generate_payouts(client: Client, period: date) -> list[Payout]:
    """Creates or refreshes the month's draft payout of every owner. A paid payout is never changed."""
    period = month_start(period)
    payouts = []
    for owner in client.owners.all():
        amount = payout_amount(owner, period)
        payout = Payout.objects.filter(owner=owner, period=period).first()
        if payout is None:
            if amount:
                payouts.append(Payout.objects.create(owner=owner, period=period, amount=amount))
            continue
        if payout.status == Payout.Status.DRAFT:
            payout.amount = amount
            payout.save(update_fields=["amount"])
        payouts.append(payout)
    return payouts


def mark_payout_paid(payout: Payout, paid_on: date | None = None) -> Payout:
    payout.status = Payout.Status.PAID
    payout.paid_on = paid_on or timezone.localdate()
    payout.save(update_fields=["status", "paid_on"])
    return payout


def next_invoice_number(client: Client) -> str:
    with transaction.atomic():
        locked = Client.objects.select_for_update().get(pk=client.pk)
        locked.last_invoice_number += 1
        locked.save(update_fields=["last_invoice_number"])
    return f"{locked.invoice_prefix}-{locked.last_invoice_number:05d}"


def create_commission_invoice(owner: Owner, period: date, issued_on: date | None = None) -> Invoice | None:
    """One line per property with the commission of its reservations checking out in the month. None when there is nothing to invoice."""
    period = month_start(period)
    reservations = (
        Reservation.objects.active()
        .filter(rental_property__owner=owner)
        .checking_out_between(period, next_month(period))
        .select_related("rental_property")
        .order_by("rental_property__name", "check_out")
    )
    commission_per_property: dict = {}
    for reservation in reservations:
        commission_per_property.setdefault(reservation.rental_property, Decimal("0.00"))
        commission_per_property[reservation.rental_property] += reservation.commission
    if not commission_per_property:
        return None

    client = owner.client
    with transaction.atomic():
        invoice = Invoice.objects.create(
            client=client,
            owner=owner,
            number=next_invoice_number(client),
            period=period,
            issued_on=issued_on or timezone.localdate(),
        )
        InvoiceLine.objects.bulk_create(
            InvoiceLine(
                invoice=invoice,
                description=f"Management commission, {rental_property.name}, {date_format(period, 'YEAR_MONTH_FORMAT')}",
                amount_excl_vat=commission,
                vat_rate=client.vat_rate,
            )
            for rental_property, commission in commission_per_property.items()
        )
    return invoice
