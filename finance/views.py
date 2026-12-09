from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils.formats import date_format
from django.views import View
from django.views.generic import DetailView, ListView

from accounts.scoping import ClientScopedMixin
from finance.forms import GeneratePayoutsForm, PayoutFilterForm
from finance.models import Invoice, Payout
from finance.services import generate_payouts, mark_payout_paid


class PayoutListView(ClientScopedMixin, ListView):
    template_name = "finance/payout_list.html"
    context_object_name = "payouts"
    paginate_by = 25

    def get_queryset(self):
        payouts = Payout.objects.filter(owner__client=self.client).select_related("owner")
        self.filter_form = PayoutFilterForm(self.request.GET or None)
        if self.filter_form.is_valid() and self.filter_form.cleaned_data["period"]:
            payouts = payouts.filter(period=self.filter_form.cleaned_data["period"])
        return payouts

    def get_context_data(self, **kwargs):
        query = self.request.GET.copy()
        query.pop("page", None)
        return super().get_context_data(
            filter_form=self.filter_form, filter_query=query.urlencode(), generate_form=GeneratePayoutsForm(), **kwargs
        )


class GeneratePayoutsView(ClientScopedMixin, View):
    def post(self, request):
        form = GeneratePayoutsForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Pick the month to generate the payouts for.")
            return redirect("payout-list")
        period = form.cleaned_data["period"]
        payouts = generate_payouts(self.client, period)
        messages.success(request, f"{len(payouts)} payouts ready for {date_format(period, 'YEAR_MONTH_FORMAT')}.")
        return redirect(f"{reverse('payout-list')}?period={period:%Y-%m}")


class PayoutDetailView(ClientScopedMixin, DetailView):
    template_name = "finance/payout_detail.html"
    context_object_name = "payout"

    def get_queryset(self):
        return Payout.objects.filter(owner__client=self.client).select_related("owner")


class MarkPayoutPaidView(ClientScopedMixin, View):
    def post(self, request, pk):
        payout = get_object_or_404(Payout, pk=pk, owner__client=self.client, status=Payout.Status.DRAFT)
        mark_payout_paid(payout)
        messages.success(request, f"Payout to {payout.owner} marked as paid.")
        return redirect("payout-detail", pk=payout.pk)


class InvoiceListView(ClientScopedMixin, ListView):
    template_name = "finance/invoice_list.html"
    context_object_name = "invoices"
    paginate_by = 25

    def get_queryset(self):
        return Invoice.objects.filter(client=self.client).select_related("owner").prefetch_related("lines")


class InvoiceDetailView(ClientScopedMixin, DetailView):
    template_name = "finance/invoice_detail.html"
    context_object_name = "invoice"

    def get_queryset(self):
        return Invoice.objects.filter(client=self.client).select_related("owner", "client").prefetch_related("lines")
