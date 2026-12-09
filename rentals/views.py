from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, Q
from django.utils import timezone
from django.views.generic import DetailView, ListView, TemplateView

from accounts.scoping import ClientScopedMixin
from finance.models import Invoice, Payout
from rentals.dates import month_start, next_month
from rentals.forms import ReservationFilterForm
from rentals.models import Property, Reservation


class DashboardView(ClientScopedMixin, TemplateView):
    template_name = "rentals/dashboard.html"

    def get_context_data(self, **kwargs):
        today = timezone.localdate()
        reservations = Reservation.objects.filter(rental_property__client=self.client).select_related("rental_property")
        this_month = reservations.active().checking_out_between(month_start(today), next_month(today))
        return super().get_context_data(
            today=today,
            properties_count=Property.objects.filter(client=self.client).count(),
            month_reservations_count=this_month.count(),
            month_revenue=sum((reservation.total_amount for reservation in this_month), Decimal("0.00")),
            draft_payouts=Payout.objects.filter(owner__client=self.client, status=Payout.Status.DRAFT).count(),
            unpaid_invoices=Invoice.objects.filter(client=self.client, status=Invoice.Status.UNPAID).count(),
            upcoming_check_ins=reservations.active()
            .filter(check_in__gte=today, check_in__lt=today + timedelta(days=7))
            .order_by("check_in")[:8],
            recent_payouts=Payout.objects.filter(owner__client=self.client).select_related("owner")[:5],
            **kwargs,
        )


class PropertyListView(ClientScopedMixin, ListView):
    template_name = "rentals/property_list.html"
    context_object_name = "properties"

    def get_queryset(self):
        return (
            Property.objects.filter(client=self.client)
            .select_related("owner")
            .annotate(
                reservations_count=Count("reservations", filter=~Q(reservations__status=Reservation.Status.CANCELLED))
            )
        )


class PropertyDetailView(ClientScopedMixin, DetailView):
    template_name = "rentals/property_detail.html"
    context_object_name = "rental_property"

    def get_queryset(self):
        return Property.objects.filter(client=self.client).select_related("owner")

    def get_context_data(self, **kwargs):
        return super().get_context_data(reservations=self.object.reservations.all()[:30], **kwargs)


class ReservationListView(ClientScopedMixin, ListView):
    template_name = "rentals/reservation_list.html"
    context_object_name = "reservations"
    paginate_by = 25

    def get_queryset(self):
        reservations = Reservation.objects.filter(rental_property__client=self.client).select_related("rental_property")
        self.filter_form = ReservationFilterForm(self.request.GET or None)
        if self.filter_form.is_valid():
            filters = self.filter_form.cleaned_data
            if filters["guest"]:
                reservations = reservations.filter(guest_name__icontains=filters["guest"])
            if filters["status"]:
                reservations = reservations.filter(status=filters["status"])
            if filters["check_out_month"]:
                month = filters["check_out_month"]
                reservations = reservations.checking_out_between(month, next_month(month))
        return reservations

    def get_context_data(self, **kwargs):
        query = self.request.GET.copy()
        query.pop("page", None)
        return super().get_context_data(filter_form=self.filter_form, filter_query=query.urlencode(), **kwargs)
