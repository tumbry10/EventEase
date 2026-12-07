from django.test import TestCase
from django.urls import reverse

from accounts.tests.helpers import PASSWORD, make_user, signup_data
from events.models import Event
from events.tests.helpers import make_event, make_organiser
from events.tests.test_forms import valid_event_data
from registrations.models import Registration


class CoreJourneyTests(TestCase):
    """End-to-end integration tests for the four core journeys:
    publish, register, cancel (and reactivate), monitor, plus capacity ceiling.
    """

    def test_journey_publish_event(self):
        signup_resp = self.client.post(
            reverse('accounts:signup'),
            signup_data(email='host@example.com', role='host'),
            follow=True,
        )
        self.assertRedirects(signup_resp, reverse('dashboard:home'))

        create_resp = self.client.post(
            reverse('dashboard:create'),
            valid_event_data(title='Launch Day Meetup', capacity=15),
            follow=True,
        )
        self.assertRedirects(create_resp, reverse('dashboard:home'))
        self.assertContains(create_resp, 'Launch Day Meetup')

        event = Event.objects.get(title='Launch Day Meetup')
        list_resp = self.client.get(reverse('events:list'))
        self.assertContains(list_resp, 'Launch Day Meetup')

        detail_resp = self.client.get(reverse('events:detail', args=[event.pk]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, '0 of 15 spaces taken')

    def test_journey_visitor_login_and_register(self):
        organiser = make_organiser('org@example.com')
        make_user('attendee@example.com', organiser=False, first_name='Rudo')
        event = make_event(organiser, title='Design Critique', capacity=10, days=5)
        detail_url = reverse('events:detail', args=[event.pk])

        # Visitor sees login-redirect Register link preserving next
        anon_detail = self.client.get(detail_url)
        login_with_next = f"{reverse('accounts:login')}?next={detail_url}"
        self.assertContains(anon_detail, login_with_next)

        # Logging in via that link returns directly to the event detail page
        login_resp = self.client.post(
            login_with_next,
            {'username': 'attendee@example.com', 'password': PASSWORD},
            follow=True,
        )
        self.assertRedirects(login_resp, detail_url)

        # Registering increments active count and switches button to Cancel registration
        reg_resp = self.client.post(
            reverse('registrations:register', args=[event.pk]),
            follow=True,
        )
        self.assertRedirects(reg_resp, detail_url)
        self.assertContains(reg_resp, '1 of 10 spaces taken')
        self.assertContains(reg_resp, 'Cancel registration')

    def test_journey_cancel_and_reactivate(self):
        organiser = make_organiser('org@example.com')
        attendee = make_user('rudo@example.com', organiser=False)
        event = make_event(organiser, title='Bookkeeping Clinic', capacity=5, days=6)

        self.client.force_login(attendee)
        self.client.post(reverse('registrations:register', args=[event.pk]))
        original_pk = Registration.objects.get(user=attendee, event=event).pk

        mine_url = reverse('registrations:mine')
        mine_resp = self.client.get(mine_url)
        self.assertContains(mine_resp, 'Bookkeeping Clinic')

        cancel_url = f"{reverse('registrations:cancel', args=[event.pk])}?next={mine_url}"
        self.assertEqual(self.client.get(cancel_url).status_code, 200)
        cancel_resp = self.client.post(cancel_url, follow=True)
        self.assertRedirects(cancel_resp, mine_url)
        self.assertEqual(cancel_resp.context['upcoming_registrations'], [])
        self.assertContains(cancel_resp, 'You are not registered for any upcoming events yet.')
        self.assertEqual(event.spaces_remaining, 5)

        # Re-registering reactivates the exact same Registration row
        self.client.post(reverse('registrations:register', args=[event.pk]))
        reg = Registration.objects.get(user=attendee, event=event)
        self.assertEqual(reg.pk, original_pk)
        self.assertEqual(reg.status, Registration.Status.ACTIVE)
        self.assertIsNone(reg.cancelled_at)

    def test_journey_monitor_dashboard_and_attendees(self):
        organiser = make_organiser('org@example.com')
        alice = make_user('alice@example.com', organiser=False, first_name='Alice', last_name='A')
        bob = make_user('bob@example.com', organiser=False, first_name='Bob', last_name='B')
        event = make_event(organiser, title='Python Clinic', capacity=4, days=4)

        self.client.force_login(alice)
        self.client.post(reverse('registrations:register', args=[event.pk]))
        self.client.force_login(bob)
        self.client.post(reverse('registrations:register', args=[event.pk]))
        self.client.post(reverse('registrations:cancel', args=[event.pk]))

        self.client.force_login(organiser)
        dash = self.client.get(reverse('dashboard:home'))
        self.assertEqual(dash.context['summary']['event_count'], 1)
        self.assertEqual(dash.context['summary']['total_registered'], 1)
        self.assertEqual(dash.context['summary']['total_remaining'], 3)
        self.assertEqual(dash.context['summary']['overall_fill_rate'], 25)

        attendees = self.client.get(reverse('dashboard:attendees', args=[event.pk]))
        self.assertEqual(attendees.context['stats']['registered'], 1)
        self.assertEqual(attendees.context['stats']['cancelled'], 1)
        self.assertContains(attendees, 'Alice A')
        self.assertContains(attendees, 'Cancelled registrations (1)')

    def test_capacity_never_exceeded_across_multiple_users(self):
        organiser = make_organiser('org@example.com')
        event = make_event(organiser, title='Tiny Session', capacity=2, days=3)
        users = [make_user(f'u{i}@example.com', organiser=False) for i in range(4)]

        for user in users:
            self.client.force_login(user)
            self.client.post(reverse('registrations:register', args=[event.pk]))

        self.assertEqual(event.active_count, 2)
        self.assertEqual(event.spaces_remaining, 0)
        self.assertTrue(event.is_full)
