from django import forms

from rentals.forms import MonthField


class PayoutFilterForm(forms.Form):
    period = MonthField(required=False, label="Month")


class GeneratePayoutsForm(forms.Form):
    period = MonthField(label="Month")
