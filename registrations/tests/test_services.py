from django.test import TestCase

from accounts.tests.helpers import make_user
from events.forms import EventForm
from events.tests.helpers import make_event, make_organiser
from events.tests.test_forms import valid_event_data
from registrations.models import Registration
from registrations.services import (
    AlreadyRegistered,
    EventClosed,
    EventFull,
    OwnEventError,
    RegistrationNotFound,
    cancel_registration,
    register_user,
)


class RegistrationServiceTests(TestCase):
    def setUp(self):
        self.organiser = make_organiser('organiser@example.com')
        self.alice = make_user('alice@example.com', organiser=False)
        self.bob = make_user('bob@example.com', organiser=False)
        self.event = make_event(self.organiser, title='Small Workshop', capacity=1, days=5)

    def test_register_success_creates_active_registration(self):
        reg = register_user(self.alice, self.event)
        self.assertEqual(reg.status, Registration.Status.ACTIVE)
        self.assertIsNone(reg.cancelled_at)
        self.assertEqual(self.event.active_count, 1)
        self.assertEqual(self.event.spaces_remaining, 0)
        self.assertTrue(self.event.is_full)

    def test_register_rejected_when_event_full_br02(self):
        register_user(self.alice, self.event)
        with self.assertRaises(EventFull):
            register_user(self.bob, self.event)
        self.assertEqual(self.event.active_count, 1)

    def test_duplicate_active_registration_rejected_br03(self):
        register_user(self.alice, self.event)
        with self.assertRaises(AlreadyRegistered):
            register_user(self.alice, self.event)
        self.assertEqual(Registration.objects.count(), 1)

    def test_cancel_frees_space_for_another_user_br04(self):
        reg = register_user(self.alice, self.event)
        cancelled = cancel_registration(self.alice, self.event)
        self.assertEqual(cancelled.pk, reg.pk)
        self.assertEqual(cancelled.status, Registration.Status.CANCELLED)
        self.assertIsNotNone(cancelled.cancelled_at)
        self.assertEqual(self.event.spaces_remaining, 1)

        bob_reg = register_user(self.bob, self.event)
        self.assertEqual(bob_reg.status, Registration.Status.ACTIVE)
        self.assertEqual(self.event.active_count, 1)

    def test_reregister_after_cancel_reactivates_same_row_br03(self):
        original = register_user(self.alice, self.event)
        cancel_registration(self.alice, self.event)
        reactivated = register_user(self.alice, self.event)

        self.assertEqual(reactivated.pk, original.pk)
        self.assertEqual(reactivated.status, Registration.Status.ACTIVE)
        self.assertIsNone(reactivated.cancelled_at)
        self.assertEqual(Registration.objects.count(), 1)

    def test_past_event_rejected_on_register_and_cancel_br06(self):
        past_event = make_event(self.organiser, title='Past Event', capacity=5, days=-2)
        with self.assertRaises(EventClosed):
            register_user(self.alice, past_event)

        Registration.objects.create(user=self.alice, event=past_event)
        with self.assertRaises(EventClosed):
            cancel_registration(self.alice, past_event)

    def test_organiser_cannot_register_for_own_event_br09(self):
        with self.assertRaises(OwnEventError):
            register_user(self.organiser, self.event)
        self.assertEqual(self.event.active_count, 0)

    def test_other_organiser_can_register_for_another_organisers_event(self):
        other_organiser = make_organiser('other@example.com')
        reg = register_user(other_organiser, self.event)
        self.assertEqual(reg.status, Registration.Status.ACTIVE)

    def test_cancel_without_active_registration_raises_not_found(self):
        with self.assertRaises(RegistrationNotFound):
            cancel_registration(self.alice, self.event)

    def test_event_form_enforces_capacity_floor_against_real_registrations_br07(self):
        bigger = make_event(self.organiser, capacity=5, days=6)
        register_user(self.alice, bigger)
        register_user(self.bob, bigger)
        form = EventForm(data=valid_event_data(capacity=1), instance=bigger)
        self.assertFalse(form.is_valid())
        self.assertIn('capacity', form.errors)

