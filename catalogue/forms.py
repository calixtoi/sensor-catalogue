from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.forms import inlineformset_factory

from .models import Component, Specification


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': 'form-control'}))

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if not field.widget.attrs.get('class'):
                field.widget.attrs['class'] = 'form-control'


_fc = {'class': 'form-control form-control-sm'}
_fs = {'class': 'form-select form-select-sm'}


class ComponentEditForm(forms.ModelForm):
    class Meta:
        model = Component
        fields = [
            'name', 'category', 'description', 'manufacturer',
            'interface', 'resolution', 'max_range', 'node_address',
            'voltage', 'current', 'power', 'protection_class',
            'housing_material', 'housing_dimensions', 'weight',
            'protection_degree', 'temperature_range',
            'connector_type', 'pin_configuration', 'cable_length',
            'colors', 'datasheet_url', 'info_url',
        ]
        widgets = {
            'name':               forms.TextInput(attrs=_fc),
            'category':           forms.Select(attrs=_fs),
            'description':        forms.Textarea(attrs={**_fc, 'rows': 3}),
            'manufacturer':       forms.TextInput(attrs=_fc),
            'interface':          forms.TextInput(attrs=_fc),
            'resolution':         forms.TextInput(attrs=_fc),
            'max_range':          forms.TextInput(attrs=_fc),
            'node_address':       forms.TextInput(attrs=_fc),
            'voltage':            forms.TextInput(attrs=_fc),
            'current':            forms.TextInput(attrs=_fc),
            'power':              forms.TextInput(attrs=_fc),
            'protection_class':   forms.TextInput(attrs=_fc),
            'housing_material':   forms.TextInput(attrs=_fc),
            'housing_dimensions': forms.TextInput(attrs=_fc),
            'weight':             forms.TextInput(attrs=_fc),
            'protection_degree':  forms.TextInput(attrs=_fc),
            'temperature_range':  forms.TextInput(attrs=_fc),
            'connector_type':     forms.TextInput(attrs=_fc),
            'pin_configuration':  forms.Textarea(attrs={**_fc, 'rows': 2}),
            'cable_length':       forms.TextInput(attrs=_fc),
            'colors':             forms.TextInput(attrs=_fc),
            'datasheet_url':      forms.URLInput(attrs=_fc),
            'info_url':           forms.URLInput(attrs=_fc),
        }


class SpecificationForm(forms.ModelForm):
    class Meta:
        model = Specification
        fields = ['key', 'value', 'unit', 'order']
        widgets = {
            'key':   forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'value': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'unit':  forms.TextInput(attrs={'class': 'form-control form-control-sm', 'style': 'max-width:80px'}),
            'order': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'style': 'max-width:60px'}),
        }


SpecificationFormSet = inlineformset_factory(
    Component,
    Specification,
    form=SpecificationForm,
    extra=3,
    can_delete=True,
)
