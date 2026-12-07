from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.tests.helpers import make_user
from events.models import Event
from registrations.models import Registration
from registrations.services import cancel_registration, register_user

from .helpers import make_event, make_organiser
from .test_forms import valid_event_data

User = get_user_model()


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
            reverse('dashboard:attendees', args=[self.event.pk]),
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
            reverse('dashboard:attendees', args=[self.event.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)

    def test_non_owner_organiser_gets_404_on_edit_delete_and_attendees(self):
        self.client.force_login(self.other_organiser)
        edit_url = reverse('dashboard:edit', args=[self.event.pk])
        delete_url = reverse('dashboard:delete', args=[self.event.pk])
        attendees_url = reverse('dashboard:attendees', args=[self.event.pk])

        self.assertEqual(self.client.get(edit_url).status_code, 404)
        self.assertEqual(self.client.post(edit_url, valid_event_data()).status_code, 404)
        self.assertEqual(self.client.get(delete_url).status_code, 404)
        self.assertEqual(self.client.post(delete_url).status_code, 404)
        self.assertEqual(self.client.get(attendees_url).status_code, 404)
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


class EventAttendeesViewTests(TestCase):
    def setUp(self):
        self.owner = make_organiser('owner@example.com')
        self.alice = make_user('alice@example.com', organiser=False, first_name='Alice', last_name='Moyo')
        self.bob = make_user('bob@example.com', organiser=False, first_name='Bob', last_name='Dube')
        self.event = make_event(self.owner, title='Workshop', capacity=4, days=5)
        self.url = reverse('dashboard:attendees', args=[self.event.pk])
        self.client.force_login(self.owner)

    def test_dashboard_shows_summary_cards_and_attendees_link(self):
        register_user(self.alice, self.event)
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['summary']['event_count'], 1)
        self.assertEqual(response.context['summary']['total_registered'], 1)
        self.assertEqual(response.context['summary']['total_remaining'], 3)
        self.assertEqual(response.context['summary']['overall_fill_rate'], 25)
        self.assertContains(response, self.url)

    def test_attendees_list_separates_active_and_cancelled(self):
        register_user(self.alice, self.event)
        register_user(self.bob, self.event)
        cancel_registration(self.bob, self.event)

        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['stats']['registered'], 1)
        self.assertEqual(response.context['stats']['cancelled'], 1)
        self.assertEqual(response.context['stats']['remaining'], 3)
        self.assertEqual(response.context['stats']['fill_rate'], 25)

        active_emails = [r.user.email for r in response.context['page_obj']]
        cancelled_emails = [r.user.email for r in response.context['cancelled_registrations']]
        self.assertEqual(active_emails, ['alice@example.com'])
        self.assertEqual(cancelled_emails, ['bob@example.com'])
        self.assertContains(response, 'Alice Moyo')
        self.assertContains(response, 'Cancelled registrations (1)')

    def test_attendees_empty_state(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No active attendees have registered for this event yet.')
        self.assertNotContains(response, 'Cancelled registrations')

    def test_attendees_pagination_over_twenty(self):
        big_event = make_event(self.owner, title='Large Conference', capacity=50, days=7)
        users = User.objects.bulk_create(
            [
                User(
                    username=f'guest{i}@example.com',
                    email=f'guest{i}@example.com',
                    first_name=f'Guest{i}',
                    password='!',
                )
                for i in range(22)
            ]
        )
        Registration.objects.bulk_create(
            [Registration(user=u, event=big_event) for u in users]
        )

        url = reverse('dashboard:attendees', args=[big_event.pk])
        page1 = self.client.get(url)
        self.assertEqual(len(page1.context['page_obj']), 20)
        self.assertTrue(page1.context['page_obj'].has_next())

        page2 = self.client.get(f'{url}?page=2')
        self.assertEqual(len(page2.context['page_obj']), 2)
        self.assertFalse(page2.context['page_obj'].has_next())

    def test_delete_with_registrations_warns_and_cascades_br08(self):
        register_user(self.alice, self.event)
        register_user(self.bob, self.event)

        delete_url = reverse('dashboard:delete', args=[self.event.pk])
        confirm = self.client.get(delete_url)
        self.assertEqual(confirm.status_code, 200)
        self.assertContains(confirm, 'This event currently has 2 active')
        self.assertEqual(Registration.objects.filter(event=self.event).count(), 2)

        response = self.client.post(delete_url, follow=True)
        self.assertRedirects(response, reverse('dashboard:home'))
        self.assertFalse(Event.objects.filter(pk=self.event.pk).exists())
        self.assertEqual(Registration.objects.count(), 0)

    def test_event_detail_and_delete_use_bounded_queries(self):
        register_user(self.alice, self.event)
        register_user(self.bob, self.event)

        # Detail for anonymous user: 1 query (annotated event + organiser)
        anon_client = self.client_class()
        with self.assertNumQueries(1):
            resp = anon_client.get(reverse('events:detail', args=[self.event.pk]))
        self.assertEqual(resp.status_code, 200)

        # Delete confirmation for logged-in organiser: session + user + profile + annotated event
        with self.assertNumQueries(4):
            resp = self.client.get(reverse('dashboard:delete', args=[self.event.pk]))
        self.assertEqual(resp.status_code, 200)

