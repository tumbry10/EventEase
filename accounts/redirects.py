from django.urls import reverse

from .permissions import is_organiser


def role_redirect_url(user):
    """Return where a user lands after sign-up or login, based on their role."""
    if is_organiser(user):
        return reverse('dashboard:home')
    return reverse('events:list')
