from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.tests.helpers import make_user

from .helpers import make_event, make_organiser


class HomeViewTests(TestCase):
    url = reverse('events:home')

    def setUp(self):
        self.organiser = make_organiser()

    def test_renders_with_bootstrap_and_empty_state(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'bootstrap@5.3.3')
        self.assertContains(response, 'Find and join events near you')
        self.assertContains(response, 'No upcoming events are listed yet')

    def test_shows_three_soonest_upcoming_events_excluding_past(self):
        make_event(self.organiser, title='Past Event', days=-2)
        make_event(self.organiser, title='Fourth Event', days=20)
        make_event(self.organiser, title='Second Event', days=5)
        make_event(self.organiser, title='First Event', days=2)
        make_event(self.organiser, title='Third Event', days=10)

        response = self.client.get(self.url)
        titles = [e.title for e in response.context['upcoming_events']]
        self.assertEqual(titles, ['First Event', 'Second Event', 'Third Event'])
        self.assertNotContains(response, 'Past Event')
        self.assertNotContains(response, 'Fourth Event')


class EventListViewTests(TestCase):
    url = reverse('events:list')

    def setUp(self):
        self.organiser = make_organiser()

    def test_excludes_past_events_and_orders_soonest_first(self):
        make_event(self.organiser, title='Old Talk', days=-3)
        make_event(self.organiser, title='Later Talk', days=12)
        make_event(self.organiser, title='Next Talk', days=3)

        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        titles = [e.title for e in response.context['page_obj']]
        self.assertEqual(titles, ['Next Talk', 'Later Talk'])
        self.assertNotContains(response, 'Old Talk')

    def test_pagination_nine_per_page(self):
        for i in range(1, 12):
            make_event(self.organiser, title=f'Event {i:02d}', days=i)

        page1 = self.client.get(self.url)
        self.assertEqual(len(page1.context['page_obj']), 9)
        self.assertTrue(page1.context['page_obj'].has_next())

        page2 = self.client.get(f'{self.url}?page=2')
        self.assertEqual(len(page2.context['page_obj']), 2)
        self.assertFalse(page2.context['page_obj'].has_next())

    def test_keyword_search_matches_title_description_and_location(self):
        make_event(self.organiser, title='Python Clinic', description='Code', location='Room 1', days=2)
        make_event(self.organiser, title='Art Show', description='Featuring Python art', location='Gallery', days=3)
        make_event(self.organiser, title='Coffee Chat', description='Casual', location='Python Cafe', days=4)
        make_event(self.organiser, title='Unrelated', description='Gardening', location='Park', days=5)

        response = self.client.get(f'{self.url}?q=python')
        titles = [e.title for e in response.context['page_obj']]
        self.assertEqual(titles, ['Python Clinic', 'Art Show', 'Coffee Chat'])

    def test_date_filter_returns_events_on_or_after_date(self):
        make_event(self.organiser, title='Soon', days=2)
        make_event(self.organiser, title='Mid', days=10)
        make_event(self.organiser, title='Far', days=20)

        cutoff = (timezone.now() + timedelta(days=10)).date().isoformat()
        response = self.client.get(f'{self.url}?date={cutoff}')
        titles = [e.title for e in response.context['page_obj']]
        self.assertEqual(titles, ['Mid', 'Far'])

    def test_invalid_date_is_handled_gracefully(self):
        make_event(self.organiser, title='Valid Event', days=3)
        response = self.client.get(f'{self.url}?date=not-a-date')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['invalid_date'])
        self.assertContains(response, 'aria-invalid="true"')
        self.assertContains(response, 'Valid Event')

    def test_overly_long_search_keyword_shows_inline_error(self):
        make_event(self.organiser, title='Valid Event', days=3)
        long_q = 'a' * 101
        response = self.client.get(f'{self.url}?q={long_q}')
        self.assertEqual(response.status_code, 200)
        self.assertIn('q', response.context['filter_form'].errors)
        self.assertContains(response, 'Search keyword must be 100 characters or fewer.')
        self.assertContains(response, 'Valid Event')

    def test_pagination_preserves_search_query(self):
        for i in range(1, 11):
            make_event(self.organiser, title=f'Workshop {i:02d}', days=i)

        response = self.client.get(f'{self.url}?q=Workshop')
        self.assertContains(response, '?page=2&amp;q=Workshop')

    def test_placeholder_image_shown_when_no_image_uploaded(self):
        make_event(self.organiser, title='No Image Event', days=4)
        response = self.client.get(self.url)
        self.assertContains(response, 'placeholder-event.png')


class EventDetailViewTests(TestCase):
    def setUp(self):
        self.organiser = make_organiser(first_name='Tariro', last_name='Moyo')

    def test_upcoming_event_detail_displays_fields_and_placeholder(self):
        event = make_event(
            self.organiser,
            title='Django Bootcamp',
            description='Learn Django step by step.',
            location='Innovation Hub',
            capacity=30,
            days=5,
        )
        response = self.client.get(reverse('events:detail', args=[event.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Django Bootcamp')
        self.assertContains(response, 'Learn Django step by step.')
        self.assertContains(response, 'Innovation Hub')
        self.assertContains(response, 'Tariro Moyo')
        self.assertContains(response, '0 of 30 spaces taken')
        self.assertContains(response, 'placeholder-event.png')
        self.assertContains(response, reverse('accounts:login'))

    def test_past_event_shows_ended_message_and_no_register_button(self):
        event = make_event(self.organiser, title='Ended Summit', days=-2)
        response = self.client.get(reverse('events:detail', args=[event.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This event has ended.')
        self.assertNotContains(response, '>Register<')

    def test_organiser_viewing_own_event_sees_organiser_note(self):
        event = make_event(self.organiser, title='My Event', days=4)
        self.client.force_login(self.organiser)
        response = self.client.get(reverse('events:detail', args=[event.pk]))
        self.assertContains(response, 'You are organising this event.')

    def test_logged_in_attendee_sees_spaces_remaining(self):
        event = make_event(self.organiser, title='Public Talk', capacity=12, days=4)
        attendee = make_user('rudo@example.com', organiser=False)
        self.client.force_login(attendee)
        response = self.client.get(reverse('events:detail', args=[event.pk]))
        self.assertContains(response, '12 spaces remaining.')

    def test_missing_event_returns_404(self):
        response = self.client.get(reverse('events:detail', args=[99999]))
        self.assertEqual(response.status_code, 404)

