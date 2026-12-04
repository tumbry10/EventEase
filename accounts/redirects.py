from django.urls import reverse


def role_redirect_url(user):
    """Return where a user lands after sign-up or login, based on their role.

    Attendees will go to ``events:list`` (Phase 2) and organisers to
    ``dashboard:home`` (Phase 3). Until those pages exist both roles land on the homepage.
    """
    return reverse('events:home')

