from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.db import transaction
from django.db.models import Q

from .models import Profile

User = get_user_model()


class BootstrapFormMixin:
    """Apply Bootstrap classes to widgets and mark invalid fields after validation."""

    def _apply_bootstrap_classes(self):
        for field in self.fields.values():
            widget = field.widget
            css = 'form-select' if isinstance(widget, forms.Select) else 'form-control'
            existing = widget.attrs.get('class', '')
            widget.attrs['class'] = f'{existing} {css}'.strip()

    def full_clean(self):
        super().full_clean()
        for name in self.errors:
            if name in self.fields:
                widget = self.fields[name].widget
                widget.attrs['class'] = f"{widget.attrs.get('class', '')} is-invalid".strip()
                widget.attrs['aria-invalid'] = 'true'


class SignUpForm(BootstrapFormMixin, UserCreationForm):
    """Create a user (email as username) and their Profile with the chosen role."""

    ROLE_ATTEND = 'attend'
    ROLE_HOST = 'host'
    ROLE_CHOICES = [
        (ROLE_ATTEND, 'Attend events'),
        (ROLE_HOST, 'Host events'),
    ]

    first_name = forms.CharField(label='First name', max_length=150)
    last_name = forms.CharField(label='Last name', max_length=150)
    email = forms.EmailField(label='Email', max_length=150)
    role = forms.ChoiceField(label='I want to', choices=ROLE_CHOICES, initial=ROLE_ATTEND)

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password2'].label = 'Confirm password'
        self.fields['first_name'].widget.attrs['autocomplete'] = 'given-name'
        self.fields['last_name'].widget.attrs['autocomplete'] = 'family-name'
        self.fields['email'].widget.attrs['autocomplete'] = 'email'
        self.order_fields(['first_name', 'last_name', 'email', 'password1', 'password2', 'role'])
        self._apply_bootstrap_classes()

    def clean_first_name(self):
        return self.cleaned_data['first_name'].strip()

    def clean_last_name(self):
        return self.cleaned_data['last_name'].strip()

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(Q(email__iexact=email) | Q(username__iexact=email)).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def _post_clean(self):
        # Set the username before model validation and password similarity checks run.
        email = self.cleaned_data.get('email')
        if email:
            self.instance.username = email
        super()._post_clean()

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            Profile.objects.create(
                user=user,
                is_organiser=self.cleaned_data['role'] == self.ROLE_HOST,
            )
        return user


class EmailAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    """Login form that uses the email address (stored as the username)."""

    error_messages = {
        **AuthenticationForm.error_messages,
        'invalid_login': 'Enter a correct email and password.',
    }

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        username = self.fields['username']
        username.label = 'Email'
        username.widget = forms.EmailInput(attrs={'autocomplete': 'email', 'autofocus': True})
        self._apply_bootstrap_classes()

    def clean(self):
        username = self.cleaned_data.get('username')
        if username:
            self.cleaned_data['username'] = username.strip().lower()
        return super().clean()

