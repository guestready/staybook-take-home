from datetime import date

from django import forms

from rentals.models import Reservation


class MonthField(forms.CharField):
    """A month picked with <input type="month">, cleaned to the first day of that month."""

    widget = forms.TextInput(attrs={"type": "month", "class": "form-control"})

    def to_python(self, value):
        value = super().to_python(value)
        if not value:
            return None
        try:
            year, month = (int(part) for part in value.split("-"))
            return date(year, month, 1)
        except ValueError:
            raise forms.ValidationError("Pick a month.")


class ReservationFilterForm(forms.Form):
    guest = forms.CharField(required=False, widget=forms.TextInput(attrs={"placeholder": "Guest name", "class": "form-control"}))
    status = forms.ChoiceField(
        required=False,
        choices=[("", "All statuses"), *Reservation.Status.choices],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    check_out_month = MonthField(required=False, label="Check-out month")
