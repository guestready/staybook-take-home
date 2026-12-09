import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Client, Membership
from finance.models import Invoice, InvoiceLine, Payout
from finance.services import create_commission_invoice, generate_payouts, mark_payout_paid
from rentals.dates import month_start, next_month, previous_month
from rentals.models import Owner, Property, Reservation

PASSWORD = "takehome123"

CLIENTS = [
    {
        "name": "Sunny Stays Lisbon",
        "invoice_prefix": "SSL",
        "vat_rate": Decimal("0.2300"),
        "user": ("anna@sunnystays.test", "Anna", "Ferreira"),
        "city": "Lisbon",
        "owners": ["Maria Santos", "João Pereira", "Helena Costa", "Rui Almeida"],
        "properties": ["Casa Azul", "Alfama Terrace", "Baixa Loft", "Belém Garden", "Graça Viewpoint", "Chiado Studio", "Príncipe Real Flat"],
    },
    {
        "name": "Rive Gauche Rentals",
        "invoice_prefix": "RGR",
        "vat_rate": Decimal("0.2000"),
        "user": ("pierre@rivegauche.test", "Pierre", "Martin"),
        "city": "Paris",
        "owners": ["Claire Dubois", "Antoine Leroy", "Sophie Bernard"],
        "properties": ["Saint-Germain Duplex", "Marais Studio", "Montmartre Attic", "Canal Saint-Martin Flat", "Latin Quarter Loft"],
    },
]

GUEST_FIRST_NAMES = ["Emma", "Liam", "Olivia", "Noah", "Mia", "Lucas", "Sofia", "Leon", "Chloé", "Mateo", "Hannah", "Arthur", "Inês", "Tom", "Yuki", "Omar"]
GUEST_LAST_NAMES = ["Smith", "Müller", "Rossi", "García", "Dupont", "Jensen", "Kowalski", "Silva", "Brown", "Novak", "Tanaka", "Haddad"]


class Command(BaseCommand):
    help = "Fills the database with two clients, their owners, properties, reservations, payouts and invoices."

    def add_arguments(self, parser):
        parser.add_argument("--if-empty", action="store_true", help="Do nothing when clients already exist.")
        parser.add_argument("--seed", type=int, default=42, help="Random seed, for the same data on every machine.")

    def handle(self, *args, **options):
        if options["if_empty"] and Client.objects.exists():
            self.stdout.write("Database already seeded.")
            return
        rng = random.Random(options["seed"])
        today = timezone.localdate()
        with transaction.atomic():
            self.create_admin()
            for spec in CLIENTS:
                client = self.create_client(spec)
                first_month = month_start(today)
                for _ in range(4):
                    first_month = previous_month(first_month)
                self.create_reservations(client, rng, start=first_month, end=next_month(next_month(today)))
                self.create_payouts_and_invoices(client, today, rng)
        self.stdout.write(self.style.SUCCESS(f"Seeded. Log in as anna@sunnystays.test or pierre@rivegauche.test, password {PASSWORD}."))

    def create_admin(self):
        get_user_model().objects.create_superuser("admin", "admin@staybook.test", PASSWORD)

    def create_client(self, spec) -> Client:
        client = Client.objects.create(name=spec["name"], invoice_prefix=spec["invoice_prefix"], vat_rate=spec["vat_rate"])
        email, first_name, last_name = spec["user"]
        user = get_user_model().objects.create_user(email, email, PASSWORD, first_name=first_name, last_name=last_name)
        Membership.objects.create(user=user, client=client)
        owners = [
            Owner.objects.create(client=client, name=name, email=f"{name.split()[0].lower()}@owners.test")
            for name in spec["owners"]
        ]
        for index, name in enumerate(spec["properties"]):
            Property.objects.create(
                client=client,
                owner=owners[index % len(owners)],
                name=name,
                city=spec["city"],
                commission_rate=Decimal(["0.1800", "0.2000", "0.2200"][index % 3]),
                cleaning_fee=Decimal(["45.00", "55.00", "65.00", "80.00"][index % 4]),
            )
        return client

    def create_reservations(self, client, rng, start, end):
        reservations = []
        for rental_property in client.properties.all():
            nightly_rate = Decimal(rng.randrange(70, 190))
            check_in = start + timedelta(days=rng.randrange(0, 4))
            while check_in < end:
                nights = rng.randrange(2, 8)
                check_out = check_in + timedelta(days=nights)
                reservations.append(
                    Reservation(
                        rental_property=rental_property,
                        guest_name=f"{rng.choice(GUEST_FIRST_NAMES)} {rng.choice(GUEST_LAST_NAMES)}",
                        check_in=check_in,
                        check_out=check_out,
                        total_amount=nightly_rate * nights + rental_property.cleaning_fee,
                        status=Reservation.Status.CANCELLED if rng.random() < 0.12 else Reservation.Status.CONFIRMED,
                        channel=rng.choices(Reservation.Channel.values, weights=[5, 4, 1])[0],
                    )
                )
                check_in = check_out + timedelta(days=rng.randrange(0, 4))
        Reservation.objects.bulk_create(reservations)

    def create_payouts_and_invoices(self, client, today, rng):
        last_month = previous_month(today)
        months = [previous_month(previous_month(last_month)), previous_month(last_month), last_month]
        for period in months:
            generate_payouts(client, period)
            for owner in client.owners.all():
                invoice = create_commission_invoice(owner, period, issued_on=next_month(period))
                if invoice:
                    self.add_linen_lines(invoice, rng)
            if period != last_month:
                for payout in Payout.objects.filter(owner__client=client, period=period):
                    mark_payout_paid(payout, paid_on=next_month(period) + timedelta(days=9))
                Invoice.objects.filter(client=client, period=period).update(status=Invoice.Status.PAID)

    def add_linen_lines(self, invoice, rng):
        """Extra lines the client's team adds by hand in the admin when it replaces linen in an owner's property."""
        for rental_property in invoice.owner.properties.all():
            if rng.random() < 0.5:
                InvoiceLine.objects.create(
                    invoice=invoice,
                    description=f"Linen replacement, {rental_property.name}",
                    amount_excl_vat=Decimal(rng.choice(["13.50", "14.50", "18.50", "22.50", "37.50"])),
                    vat_rate=invoice.client.vat_rate,
                )
