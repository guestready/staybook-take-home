from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from finance.models import InvoiceLine
from finance.services import create_commission_invoice, next_invoice_number
from rentals.models import Reservation
from rentals.tests.factories import make_client, make_owner, make_property, make_reservation, make_user

OCTOBER = date(2026, 10, 1)


class InvoiceLineTestCase(TestCase):
    def test_vat_amount(self):
        line = InvoiceLine(amount_excl_vat=Decimal("100.00"), vat_rate=Decimal("0.2300"))

        self.assertEqual(line.vat_amount, Decimal("23.00"))
        self.assertEqual(line.amount_incl_vat, Decimal("123.00"))

    def test_vat_is_rounded_half_up_to_the_cent(self):
        line = InvoiceLine(amount_excl_vat=Decimal("13.50"), vat_rate=Decimal("0.2300"))

        self.assertEqual(line.vat_amount, Decimal("3.11"))


class InvoiceNumberTestCase(TestCase):
    def test_numbers_follow_each_other_per_client(self):
        client_a = make_client(invoice_prefix="AAA")
        client_b = make_client(invoice_prefix="BBB")

        self.assertEqual(next_invoice_number(client_a), "AAA-00001")
        self.assertEqual(next_invoice_number(client_a), "AAA-00002")
        self.assertEqual(next_invoice_number(client_b), "BBB-00001")


class CommissionInvoiceTestCase(TestCase):
    def setUp(self):
        self.owner = make_owner(make_client(vat_rate=Decimal("0.2000")))

    def test_one_line_per_property_with_its_commission(self):
        casa = make_property(self.owner, name="Casa", commission_rate=Decimal("0.2000"), cleaning_fee=Decimal("50.00"))
        loft = make_property(self.owner, name="Loft", commission_rate=Decimal("0.1800"), cleaning_fee=Decimal("40.00"))
        make_reservation(casa, total_amount=Decimal("450.00"))
        make_reservation(casa, check_in=date(2026, 10, 20), check_out=date(2026, 10, 22), total_amount=Decimal("250.00"))
        make_reservation(loft, total_amount=Decimal("340.00"))

        invoice = create_commission_invoice(self.owner, OCTOBER, issued_on=date(2026, 11, 1))

        self.assertEqual([(line.amount_excl_vat, line.vat_rate) for line in invoice.lines.all()], [
            (Decimal("120.00"), Decimal("0.2000")),
            (Decimal("54.00"), Decimal("0.2000")),
        ])
        self.assertEqual(invoice.total_excl_vat, Decimal("174.00"))
        self.assertEqual(invoice.total_vat, Decimal("34.80"))
        self.assertEqual(invoice.total_incl_vat, Decimal("208.80"))

    def test_leaves_out_cancelled_reservations(self):
        rental_property = make_property(self.owner)
        make_reservation(rental_property, total_amount=Decimal("450.00"))
        make_reservation(rental_property, total_amount=Decimal("900.00"), status=Reservation.Status.CANCELLED)

        invoice = create_commission_invoice(self.owner, OCTOBER)

        self.assertEqual(invoice.total_excl_vat, Decimal("80.00"))

    def test_nothing_to_invoice(self):
        self.assertIsNone(create_commission_invoice(self.owner, OCTOBER))


class InvoiceViewsTestCase(TestCase):
    def setUp(self):
        self.client_record = make_client()
        owner = make_owner(self.client_record)
        make_reservation(make_property(owner))
        self.invoice = create_commission_invoice(owner, OCTOBER)
        other_owner = make_owner(make_client())
        make_reservation(make_property(other_owner))
        self.other_invoice = create_commission_invoice(other_owner, OCTOBER)
        self.client.force_login(make_user(self.client_record))

    def test_list_shows_only_the_users_client(self):
        response = self.client.get(reverse("invoice-list"))

        self.assertContains(response, self.invoice.number)
        self.assertNotContains(response, self.other_invoice.number)

    def test_invoice_of_another_client_is_not_found(self):
        response = self.client.get(reverse("invoice-detail", args=[self.other_invoice.pk]))

        self.assertEqual(response.status_code, 404)

    def test_detail_shows_the_total(self):
        response = self.client.get(reverse("invoice-detail", args=[self.invoice.pk]))

        self.assertContains(response, "€98.40")
