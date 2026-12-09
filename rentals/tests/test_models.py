from datetime import date
from decimal import Decimal

from django.test import TestCase

from rentals.models import Reservation
from rentals.tests.factories import make_client, make_owner, make_property, make_reservation


class ReservationAmountsTestCase(TestCase):
    def setUp(self):
        owner = make_owner(make_client())
        self.rental_property = make_property(owner, commission_rate=Decimal("0.2000"), cleaning_fee=Decimal("50.00"))

    def test_commission_is_taken_on_the_accommodation_amount(self):
        reservation = make_reservation(self.rental_property, total_amount=Decimal("450.00"))

        self.assertEqual(reservation.accommodation_amount, Decimal("400.00"))
        self.assertEqual(reservation.commission, Decimal("80.00"))
        self.assertEqual(reservation.owner_net, Decimal("320.00"))

    def test_commission_is_rounded_half_up_to_the_cent(self):
        self.rental_property.commission_rate = Decimal("0.1800")
        self.rental_property.save()
        reservation = make_reservation(self.rental_property, total_amount=Decimal("100.25"))

        self.assertEqual(reservation.commission, Decimal("9.05"))

    def test_nights(self):
        reservation = make_reservation(self.rental_property, check_in=date(2026, 10, 10), check_out=date(2026, 10, 14))

        self.assertEqual(reservation.nights, 4)


class ReservationQuerySetTestCase(TestCase):
    def setUp(self):
        self.rental_property = make_property(make_owner(make_client()))

    def test_active_leaves_out_cancelled_reservations(self):
        confirmed = make_reservation(self.rental_property)
        make_reservation(self.rental_property, status=Reservation.Status.CANCELLED)

        self.assertQuerySetEqual(Reservation.objects.active(), [confirmed])

    def test_checking_out_between_counts_the_start_day_and_not_the_end_day(self):
        first_day = make_reservation(self.rental_property, check_in=date(2026, 9, 28), check_out=date(2026, 10, 1))
        make_reservation(self.rental_property, check_in=date(2026, 10, 29), check_out=date(2026, 11, 1))

        self.assertQuerySetEqual(
            Reservation.objects.checking_out_between(date(2026, 10, 1), date(2026, 11, 1)), [first_day]
        )
