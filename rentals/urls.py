from django.urls import path

from rentals import views

urlpatterns = [
    path("", views.DashboardView.as_view(), name="dashboard"),
    path("properties/", views.PropertyListView.as_view(), name="property-list"),
    path("properties/<int:pk>/", views.PropertyDetailView.as_view(), name="property-detail"),
    path("reservations/", views.ReservationListView.as_view(), name="reservation-list"),
]
