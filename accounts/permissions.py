from functools import wraps

from django.core.exceptions import PermissionDenied

from .models import Profile


def is_organiser(user):
    """Return True if the user is logged in and has an organiser profile."""
    if not user.is_authenticated:
        return False
    try:
        return user.profile.is_organiser
    except Profile.DoesNotExist:
        return False


def organiser_required(view_func):
    """Deny access (403) unless ``request.user`` is an organiser.

    Apply ``@login_required`` above this decorator so visitors are sent to log in first.
    """

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_organiser(request.user):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper

