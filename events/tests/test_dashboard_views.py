from django.test import TestCase
from django.urls import reverse

from accounts.tests.helpers import make_user
from events.models import Event

from .helpers import make_event, make_organiser
from .test_forms import valid_event_data


class DashboardPermissionTests(TestCase):
    def setUp(self):
        self.owner = make_organiser('owner@example.com')
        self.other_organiser = make_organiser('other@example.com')
        self.attendee = make_user('attendee@example.com', organiser=False)
        self.event = make_event(self.owner, title='Owner Event', days=6)

    def test_visitor_redirected_to_login_for_all_dashboard_routes(self):
        urls = [
            reverse('dashboard:home'),
            reverse('dashboard:create'),
            reverse('dashboard:edit', args=[self.event.pk]),
            reverse('dashboard:delete', args=[self.event.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse('accounts:login'), response.url)

    def test_attendee_gets_403_for_all_dashboard_routes(self):
        self.client.force_login(self.attendee)
        urls = [
            reverse('dashboard:home'),
            reverse('dashboard:create'),
            reverse('dashboard:edit', args=[self.event.pk]),
            reverse('dashboard:delete', args=[self.event.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)

    def test_non_owner_organiser_gets_404_on_edit_and_delete(self):
        self.client.force_login(self.other_organiser)
        edit_url = reverse('dashboard:edit', args=[self.event.pk])
        delete_url = reverse('dashboard:delete', args=[self.event.pk])

        self.assertEqual(self.client.get(edit_url).status_code, 404)
        self.assertEqual(self.client.post(edit_url, valid_event_data()).status_code, 404)
        self.assertEqual(self.client.get(delete_url).status_code, 404)
        self.assertEqual(self.client.post(delete_url).status_code, 404)
        self.assertTrue(Event.objects.filter(pk=self.event.pk).exists())


class DashboardCrudTests(TestCase):
    def setUp(self):
        self.owner = make_organiser('owner@example.com')
        self.other = make_organiser('other@example.com')
        self.client.force_login(self.owner)

    def test_dashboard_lists_only_own_events(self):
        make_event(self.owner, title='My Own Event', days=4)
        make_event(self.other, title='Someone Else Event', days=5)

        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'My Own Event')
        self.assertNotContains(response, 'Someone Else Event')

    def test_dashboard_empty_state(self):
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'You have not created any events yet.')

    def test_create_event_sets_organiser_and_publishes_immediately(self):
        response = self.client.post(
            reverse('dashboard:create'),
            valid_event_data(title='Brand New Event'),
            follow=True,
        )
        self.assertRedirects(response, reverse('dashboard:home'))
        self.assertContains(response, 'Event &quot;Brand New Event&quot; created.')

        event = Event.objects.get(title='Brand New Event')
        self.assertEqual(event.organiser, self.owner)

        public_list = self.client.get(reverse('events:list'))
        self.assertContains(public_list, 'Brand New Event')

    def test_edit_event_updates_fields(self):
        event = make_event(self.owner, title='Original Title', capacity=20, days=5)
        response = self.client.post(
            reverse('dashboard:edit', args=[event.pk]),
            valid_event_data(title='Updated Title', capacity=35),
            follow=True,
        )
        self.assertRedirects(response, reverse('dashboard:home'))
        self.assertContains(response, 'Event &quot;Updated Title&quot; updated.')

        event.refresh_from_db()
        self.assertEqual(event.title, 'Updated Title')
        self.assertEqual(event.capacity, 35)

    def test_delete_get_shows_confirmation_and_does_not_delete(self):
        event = make_event(self.owner, title='To Be Deleted', days=5)
        response = self.client.get(reverse('dashboard:delete', args=[event.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'events/confirm_delete.html')
        self.assertContains(response, 'To Be Deleted')
        self.assertTrue(Event.objects.filter(pk=event.pk).exists())

    def test_delete_post_removes_event(self):
        event = make_event(self.owner, title='To Be Deleted', days=5)
        response = self.client.post(
            reverse('dashboard:delete', args=[event.pk]),
            follow=True,
        )
        self.assertRedirects(response, reverse('dashboard:home'))
        self.assertContains(response, 'Event &quot;To Be Deleted&quot; deleted.')
        self.assertFalse(Event.objects.filter(pk=event.pk).exists())

