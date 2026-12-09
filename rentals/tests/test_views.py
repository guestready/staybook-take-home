from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from rentals.tests.factories import make_client, make_owner, make_property, make_reservation, make_user


class ClientScopingTestCase(TestCase):
    def setUp(self):
        self.client_a = make_client(name="Client A")
        self.client_b = make_client(name="Client B")
        self.property_a = make_property(make_owner(self.client_a), name="Casa A")
        self.property_b = make_property(make_owner(self.client_b), name="Casa B")
        make_reservation(self.property_a, guest_name="Guest of A")
        make_reservation(self.property_b, guest_name="Guest of B")
        self.client.force_login(make_user(self.client_a))

    def test_property_list_shows_only_the_users_client(self):
        response = self.client.get(reverse("property-list"))

        self.assertContains(response, "Casa A")
        self.assertNotContains(response, "Casa B")

    def test_property_of_another_client_is_not_found(self):
        response = self.client.get(reverse("property-detail", args=[self.property_b.pk]))

        self.assertEqual(response.status_code, 404)

    def test_reservation_list_shows_only_the_users_client(self):
        response = self.client.get(reverse("reservation-list"))

        self.assertContains(response, "Guest of A")
        self.assertNotContains(response, "Guest of B")


class LoginRequiredTestCase(TestCase):
    def test_pages_redirect_to_login(self):
        for name in ["dashboard", "property-list", "reservation-list", "payout-list", "invoice-list"]:
            with self.subTest(name):
                response = self.client.get(reverse(name))
                self.assertRedirects(response, f"{reverse('login')}?next={reverse(name)}")

    def test_user_without_a_client_is_refused(self):
        self.client.force_login(get_user_model().objects.create_user("nobody", "nobody@example.test", "password"))

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 403)


class DashboardTestCase(TestCase):
    def test_dashboard_renders(self):
        client = make_client(name="Sunny Stays")
        self.client.force_login(make_user(client))

        response = self.client.get(reverse("dashboard"))

        self.assertContains(response, "Sunny Stays")
