from django import forms
from products.models import Product


class StockUpdateForm(forms.Form):
    ACTIONS = [
        ('add', 'Add Stock'),
        ('reduce', 'Reduce Stock'),
        ('adjust', 'Set Exact Quantity'),
    ]
    action = forms.ChoiceField(choices=ACTIONS, widget=forms.Select(attrs={'class': 'form-select'}))
    quantity = forms.IntegerField(min_value=0, widget=forms.NumberInput(attrs={'class': 'form-control'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}))
