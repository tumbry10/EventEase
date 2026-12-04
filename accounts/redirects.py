from django.urls import reverse


def role_redirect_url(user):
    """Return where a user lands after sign-up or login, based on their role.

    Attendees go to ``events:list``; organisers will go to ``dashboard:home``
    once the organiser dashboard is added in Phase 3.
    """
    return reverse('events:list')
