from datetime import date
from decimal import Decimal
from itertools import count

from django.contrib.auth import get_user_model

from accounts.models import Client, Membership
from rentals.models import Owner, Property, Reservation

_sequence = count(1)


def make_client(**fields) -> Client:
    number = next(_sequence)
    return Client.objects.create(
        **{"name": f"Client {number}", "invoice_prefix": f"C{number}", "vat_rate": Decimal("0.2300"), **fields}
    )


def make_user(client: Client, email: str | None = None):
    email = email or f"user{next(_sequence)}@example.test"
    user = get_user_model().objects.create_user(email, email, "password")
    Membership.objects.create(user=user, client=client)
    return user


def make_owner(client: Client, **fields) -> Owner:
    return Owner.objects.create(**{"client": client, "name": f"Owner {next(_sequence)}", "email": "owner@example.test", **fields})


def make_property(owner: Owner, **fields) -> Property:
    return Property.objects.create(
        **{
            "client": owner.client,
            "owner": owner,
            "name": f"Property {next(_sequence)}",
            "city": "Lisbon",
            "commission_rate": Decimal("0.2000"),
            "cleaning_fee": Decimal("50.00"),
            **fields,
        }
    )


def make_reservation(rental_property: Property, **fields) -> Reservation:
    return Reservation.objects.create(
        **{
            "rental_property": rental_property,
            "guest_name": "Guest",
            "check_in": date(2026, 10, 10),
            "check_out": date(2026, 10, 14),
            "total_amount": Decimal("450.00"),
            "channel": Reservation.Channel.AIRBNB,
            **fields,
        }
    )
