from django.test import TestCase

from accounts.tests.helpers import make_user
from events.selectors import (
    event_stats,
    organiser_events_with_counts,
    organiser_summary,
)
from registrations.models import Registration
from registrations.services import cancel_registration, register_user

from .helpers import make_event, make_organiser


class SelectorTests(TestCase):
    def setUp(self):
        self.organiser = make_organiser('org@example.com')
        self.other = make_organiser('other@example.com')
        self.alice = make_user('alice@example.com', organiser=False)
        self.bob = make_user('bob@example.com', organiser=False)
        self.cara = make_user('cara@example.com', organiser=False)

    def test_event_stats_empty_event(self):
        event = make_event(self.organiser, capacity=20)
        self.assertEqual(
            event_stats(event),
            {
                'registered': 0,
                'capacity': 20,
                'remaining': 20,
                'cancelled': 0,
                'fill_rate': 0,
            },
        )

    def test_event_stats_counts_active_and_cancelled_separately(self):
        event = make_event(self.organiser, capacity=4)
        register_user(self.alice, event)
        register_user(self.bob, event)
        register_user(self.cara, event)
        cancel_registration(self.cara, event)

        self.assertEqual(
            event_stats(event),
            {
                'registered': 2,
                'capacity': 4,
                'remaining': 2,
                'cancelled': 1,
                'fill_rate': 50,
            },
        )

    def test_organiser_summary_with_no_events(self):
        self.assertEqual(
            organiser_summary(self.organiser),
            {
                'event_count': 0,
                'total_registered': 0,
                'total_capacity': 0,
                'total_remaining': 0,
                'overall_fill_rate': 0,
            },
        )

    def test_organiser_summary_aggregates_only_own_events_and_active_regs(self):
        e1 = make_event(self.organiser, title='E1', capacity=10, days=3)
        e2 = make_event(self.organiser, title='E2', capacity=10, days=6)
        other_event = make_event(self.other, title='Other', capacity=5, days=4)

        register_user(self.alice, e1)
        register_user(self.bob, e1)
        register_user(self.cara, e2)
        cancel_registration(self.cara, e2)
        register_user(self.alice, other_event)

        summary = organiser_summary(self.organiser)
        self.assertEqual(
            summary,
            {
                'event_count': 2,
                'total_registered': 2,
                'total_capacity': 20,
                'total_remaining': 18,
                'overall_fill_rate': 10,
            },
        )

    def test_organiser_events_with_counts_avoids_per_row_queries(self):
        for i in range(5):
            ev = make_event(self.organiser, title=f'Event {i}', capacity=10, days=i + 1)
            Registration.objects.create(user=self.alice, event=ev)

        with self.assertNumQueries(1):
            events = list(organiser_events_with_counts(self.organiser))
            counts = [e.active_count for e in events]
            remaining = [e.spaces_remaining for e in events]

        self.assertEqual(counts, [1, 1, 1, 1, 1])
        self.assertEqual(remaining, [9, 9, 9, 9, 9])

