from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from accounts.models import Profile
from events.models import Event

User = get_user_model()


class SeedDemoCommandTests(TestCase):
    def test_seed_demo_creates_users_and_events_idempotently(self):
        out = StringIO()
        call_command('seed_demo', stdout=out)

        self.assertEqual(User.objects.count(), 4)
        self.assertEqual(Profile.objects.filter(is_organiser=True).count(), 1)
        self.assertEqual(Profile.objects.filter(is_organiser=False).count(), 3)
        self.assertEqual(Event.objects.count(), 13)
        self.assertEqual(sum(1 for e in Event.objects.all() if not e.is_past), 11)
        self.assertEqual(sum(1 for e in Event.objects.all() if e.is_past), 2)

        # Re-running should not duplicate any records
        call_command('seed_demo', stdout=StringIO())
        self.assertEqual(User.objects.count(), 4)
        self.assertEqual(Event.objects.count(), 13)

    def test_seed_demo_refresh_dates_moves_aged_event_back_to_upcoming(self):
        from datetime import timedelta

        from django.utils import timezone

        call_command('seed_demo', stdout=StringIO())
        workshop = Event.objects.get(title='Community Python Workshop')
        workshop.start_datetime = timezone.now() - timedelta(days=10)
        workshop.save(update_fields=['start_datetime'])
        self.assertTrue(workshop.is_past)

        call_command('seed_demo', '--refresh-dates', stdout=StringIO())
        workshop.refresh_from_db()
        self.assertFalse(workshop.is_past)
        self.assertEqual(Event.objects.count(), 13)

