from datetime import timedelta

from django.utils import timezone

from accounts.tests.helpers import make_user
from events.models import Event


def make_organiser(email='organiser@example.com', first_name='Tariro', last_name='Moyo'):
    return make_user(email=email, organiser=True, first_name=first_name, last_name=last_name)


def make_event(organiser=None, days=5, **overrides):
    if organiser is None:
        organiser = make_organiser()
    defaults = {
        'organiser': organiser,
        'title': 'Community Workshop',
        'description': 'Hands-on session for local makers.',
        'location': 'Harare Hub',
        'start_datetime': timezone.now() + timedelta(days=days),
        'capacity': 20,
    }
    defaults.update(overrides)
    return Event.objects.create(**defaults)

