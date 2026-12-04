from django.db import IntegrityError
from django.test import TestCase

from accounts.tests.helpers import make_user
from events.tests.helpers import make_event, make_organiser
from registrations.models import Registration


class RegistrationModelTests(TestCase):
    def setUp(self):
        self.organiser = make_organiser()
        self.attendee = make_user('rudo@example.com', organiser=False)
        self.event = make_event(self.organiser, title='Python Workshop', capacity=10)

    def test_default_status_is_active_and_str(self):
        reg = Registration.objects.create(user=self.attendee, event=self.event)
        self.assertEqual(reg.status, Registration.Status.ACTIVE)
        self.assertIsNone(reg.cancelled_at)
        self.assertEqual(str(reg), 'rudo@example.com -> Python Workshop (active)')

    def test_unique_user_event_constraint(self):
        Registration.objects.create(user=self.attendee, event=self.event)
        with self.assertRaises(IntegrityError):
            Registration.objects.create(user=self.attendee, event=self.event)

    def test_deleting_event_cascades_registrations(self):
        Registration.objects.create(user=self.attendee, event=self.event)
        self.event.delete()
        self.assertFalse(Registration.objects.exists())

    def test_event_properties_count_only_active_registrations(self):
        other = make_user('tendai@example.com', organiser=False)
        Registration.objects.create(
            user=self.attendee, event=self.event, status=Registration.Status.ACTIVE
        )
        Registration.objects.create(
            user=other, event=self.event, status=Registration.Status.CANCELLED
        )
        self.assertEqual(self.event.active_count, 1)
        self.assertEqual(self.event.spaces_remaining, 9)
        self.assertFalse(self.event.is_full)
        self.assertEqual(self.event.fill_rate, 10)

