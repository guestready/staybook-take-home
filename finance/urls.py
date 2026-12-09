from django.urls import path

from finance import views

urlpatterns = [
    path("payouts/", views.PayoutListView.as_view(), name="payout-list"),
    path("payouts/generate/", views.GeneratePayoutsView.as_view(), name="payout-generate"),
    path("payouts/<int:pk>/", views.PayoutDetailView.as_view(), name="payout-detail"),
    path("payouts/<int:pk>/mark-paid/", views.MarkPayoutPaidView.as_view(), name="payout-mark-paid"),
    path("invoices/", views.InvoiceListView.as_view(), name="invoice-list"),
    path("invoices/<int:pk>/", views.InvoiceDetailView.as_view(), name="invoice-detail"),
]
