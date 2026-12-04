from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from events.models import Event

from .helpers import make_event, make_organiser


class EventModelTests(TestCase):
    def setUp(self):
        self.organiser = make_organiser()

    def test_str_returns_title(self):
        event = make_event(self.organiser, title='Django Meetup')
        self.assertEqual(str(event), 'Django Meetup')

    def test_default_ordering_is_soonest_first(self):
        later = make_event(self.organiser, title='Later', days=10)
        sooner = make_event(self.organiser, title='Sooner', days=2)
        self.assertEqual(list(Event.objects.all()), [sooner, later])

    def test_is_past_false_for_future_event(self):
        event = make_event(self.organiser, days=1)
        self.assertFalse(event.is_past)

    def test_is_past_true_for_past_event(self):
        event = make_event(self.organiser, days=-1)
        self.assertTrue(event.is_past)

    def test_capacity_properties_with_zero_registrations(self):
        event = make_event(self.organiser, capacity=25)
        self.assertEqual(event.active_count, 0)
        self.assertEqual(event.spaces_remaining, 25)
        self.assertFalse(event.is_full)
        self.assertEqual(event.fill_rate, 0)

    def test_capacity_properties_respect_annotated_count(self):
        event = make_event(self.organiser, capacity=10)
        event._active_count = 10
        self.assertEqual(event.active_count, 10)
        self.assertEqual(event.spaces_remaining, 0)
        self.assertTrue(event.is_full)
        self.assertEqual(event.fill_rate, 100)

    def test_zero_capacity_fails_validation(self):
        event = Event(
            organiser=self.organiser,
            title='Zero Cap',
            description='Invalid capacity',
            location='Hall A',
            start_datetime=timezone.now() + timedelta(days=3),
            capacity=0,
        )
        with self.assertRaises(ValidationError):
            event.full_clean()

