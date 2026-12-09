from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from finance.models import Payout
from finance.services import generate_payouts, mark_payout_paid, payout_amount
from rentals.tests.factories import make_client, make_owner, make_property, make_reservation, make_user

OCTOBER = date(2026, 10, 1)


class PayoutAmountTestCase(TestCase):
    def setUp(self):
        self.owner = make_owner(make_client())
        self.rental_property = make_property(self.owner, commission_rate=Decimal("0.2000"), cleaning_fee=Decimal("50.00"))

    def test_sums_the_owner_net_of_the_months_check_outs(self):
        make_reservation(self.rental_property, check_out=date(2026, 10, 14), total_amount=Decimal("450.00"))
        make_reservation(self.rental_property, check_in=date(2026, 10, 20), check_out=date(2026, 10, 25), total_amount=Decimal("250.00"))

        self.assertEqual(payout_amount(self.owner, OCTOBER), Decimal("480.00"))

    def test_leaves_out_other_months(self):
        make_reservation(self.rental_property, check_in=date(2026, 10, 29), check_out=date(2026, 11, 2))

        self.assertEqual(payout_amount(self.owner, OCTOBER), Decimal("0.00"))

    def test_leaves_out_other_owners(self):
        other_owner = make_owner(self.owner.client)
        make_reservation(make_property(other_owner))

        self.assertEqual(payout_amount(self.owner, OCTOBER), Decimal("0.00"))


class GeneratePayoutsTestCase(TestCase):
    def setUp(self):
        self.client_record = make_client()
        self.owner = make_owner(self.client_record)
        self.rental_property = make_property(self.owner)
        make_reservation(self.rental_property, total_amount=Decimal("450.00"))

    def test_creates_one_draft_payout_per_owner(self):
        payouts = generate_payouts(self.client_record, OCTOBER)

        self.assertEqual(len(payouts), 1)
        self.assertEqual(payouts[0].amount, Decimal("320.00"))
        self.assertEqual(payouts[0].status, Payout.Status.DRAFT)

    def test_skips_owners_with_nothing_to_pay(self):
        make_owner(self.client_record)

        self.assertEqual(len(generate_payouts(self.client_record, OCTOBER)), 1)

    def test_refreshes_a_draft_payout(self):
        payout = generate_payouts(self.client_record, OCTOBER)[0]
        make_reservation(self.rental_property, check_in=date(2026, 10, 20), check_out=date(2026, 10, 25), total_amount=Decimal("250.00"))

        generate_payouts(self.client_record, OCTOBER)

        payout.refresh_from_db()
        self.assertEqual(payout.amount, Decimal("480.00"))

    def test_never_changes_a_paid_payout(self):
        payout = mark_payout_paid(generate_payouts(self.client_record, OCTOBER)[0], paid_on=date(2026, 11, 10))
        make_reservation(self.rental_property, check_in=date(2026, 10, 20), check_out=date(2026, 10, 25), total_amount=Decimal("250.00"))

        generate_payouts(self.client_record, OCTOBER)

        payout.refresh_from_db()
        self.assertEqual(payout.amount, Decimal("320.00"))


class PayoutViewsTestCase(TestCase):
    def setUp(self):
        self.client_record = make_client()
        owner = make_owner(self.client_record, name="Maria Santos")
        make_reservation(make_property(owner))
        self.payout = generate_payouts(self.client_record, OCTOBER)[0]
        self.other_payout = Payout.objects.create(owner=make_owner(make_client()), period=OCTOBER, amount=Decimal("10.00"))
        self.client.force_login(make_user(self.client_record))

    def test_list_shows_only_the_users_client(self):
        response = self.client.get(reverse("payout-list"))

        self.assertContains(response, "Maria Santos")
        self.assertNotContains(response, self.other_payout.owner.name)

    def test_payout_of_another_client_is_not_found(self):
        response = self.client.get(reverse("payout-detail", args=[self.other_payout.pk]))

        self.assertEqual(response.status_code, 404)

    def test_generate_from_the_page(self):
        response = self.client.post(reverse("payout-generate"), {"period": "2026-10"})

        self.assertRedirects(response, f"{reverse('payout-list')}?period=2026-10")

    def test_mark_as_paid(self):
        self.client.post(reverse("payout-mark-paid", args=[self.payout.pk]))

        self.payout.refresh_from_db()
        self.assertEqual(self.payout.status, Payout.Status.PAID)
