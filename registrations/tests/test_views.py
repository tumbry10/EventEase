from django.test import TestCase
from django.urls import reverse

from accounts.tests.helpers import make_user
from events.tests.helpers import make_event, make_organiser
from registrations.models import Registration
from registrations.services import register_user


class RegistrationViewTests(TestCase):
    def setUp(self):
        self.organiser = make_organiser('organiser@example.com')
        self.alice = make_user('alice@example.com', organiser=False, first_name='Alice')
        self.bob = make_user('bob@example.com', organiser=False, first_name='Bob')
        self.event = make_event(self.organiser, title='Community Meetup', capacity=1, days=5)
        self.detail_url = reverse('events:detail', args=[self.event.pk])
        self.register_url = reverse('registrations:register', args=[self.event.pk])
        self.cancel_url = reverse('registrations:cancel', args=[self.event.pk])
        self.mine_url = reverse('registrations:mine')

    def test_visitor_redirected_to_login_for_registration_routes(self):
        for url in (self.cancel_url, self.mine_url):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse('accounts:login'), response.url)

        post_resp = self.client.post(self.register_url)
        self.assertEqual(post_resp.status_code, 302)
        self.assertIn(reverse('accounts:login'), post_resp.url)

    def test_register_get_not_allowed(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.register_url)
        self.assertEqual(response.status_code, 405)

    def test_register_post_succeeds_and_updates_detail_panel(self):
        self.client.force_login(self.alice)
        response = self.client.post(self.register_url, follow=True)
        self.assertRedirects(response, self.detail_url)
        self.assertContains(response, 'You are registered for &quot;Community Meetup&quot;.')
        self.assertContains(response, 'Cancel registration')
        self.assertContains(response, '1 of 1 spaces taken')

    def test_register_post_when_full_shows_warning(self):
        register_user(self.alice, self.event)
        self.client.force_login(self.bob)

        detail = self.client.get(self.detail_url)
        self.assertContains(detail, 'Event full')

        response = self.client.post(self.register_url, follow=True)
        self.assertRedirects(response, self.detail_url)
        self.assertContains(response, 'This event is full.')

    def test_register_post_on_own_event_shows_warning_br09(self):
        self.client.force_login(self.organiser)
        response = self.client.post(self.register_url, follow=True)
        self.assertRedirects(response, self.detail_url)
        self.assertContains(response, 'You cannot register for your own event.')

    def test_cancel_get_shows_confirmation_and_post_cancels(self):
        register_user(self.alice, self.event)
        self.client.force_login(self.alice)

        confirm = self.client.get(self.cancel_url)
        self.assertEqual(confirm.status_code, 200)
        self.assertTemplateUsed(confirm, 'registrations/confirm_cancel.html')
        self.assertEqual(self.event.active_count, 1)

        response = self.client.post(self.cancel_url, follow=True)
        self.assertRedirects(response, self.detail_url)
        self.assertContains(
            response, 'Your registration for &quot;Community Meetup&quot; has been cancelled.'
        )
        self.assertEqual(self.event.active_count, 0)
        self.assertEqual(self.event.spaces_remaining, 1)

    def test_cancel_by_non_registrant_returns_404(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(self.cancel_url).status_code, 404)
        self.assertEqual(self.client.post(self.cancel_url).status_code, 404)

    def test_my_registrations_shows_only_own_active_registrations(self):
        other_event = make_event(self.organiser, title='Other Event', capacity=5, days=8)
        register_user(self.alice, self.event)
        register_user(self.bob, other_event)
        Registration.objects.create(
            user=self.alice, event=other_event, status=Registration.Status.CANCELLED
        )

        self.client.force_login(self.alice)
        response = self.client.get(self.mine_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Community Meetup')
        self.assertNotContains(response, 'Other Event')

    def test_my_registrations_empty_state(self):
        self.client.force_login(self.alice)
        response = self.client.get(self.mine_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'You are not registered for any upcoming events yet.')

    def test_cancel_from_my_registrations_respects_next(self):
        register_user(self.alice, self.event)
        self.client.force_login(self.alice)
        response = self.client.post(
            f'{self.cancel_url}?next={self.mine_url}',
            follow=True,
        )
        self.assertRedirects(response, self.mine_url)
        self.assertEqual(self.event.active_count, 0)

    def test_register_post_on_past_event_rejected_br06(self):
        past = make_event(self.organiser, title='Past Talk', capacity=5, days=-2)
        self.client.force_login(self.alice)
        response = self.client.post(
            reverse('registrations:register', args=[past.pk]),
            follow=True,
        )
        self.assertRedirects(response, reverse('events:detail', args=[past.pk]))
        self.assertContains(response, 'This event has already started or ended.')
        self.assertFalse(Registration.objects.filter(user=self.alice, event=past).exists())

    def test_cancel_get_and_post_on_past_event_rejected_br06(self):
        past = make_event(self.organiser, title='Past Talk', capacity=5, days=-2)
        reg = Registration.objects.create(user=self.alice, event=past)
        self.client.force_login(self.alice)

        get_resp = self.client.get(
            reverse('registrations:cancel', args=[past.pk]),
            follow=True,
        )
        self.assertRedirects(get_resp, reverse('events:detail', args=[past.pk]))
        self.assertContains(get_resp, 'Registrations cannot be cancelled after an event has started.')

        post_resp = self.client.post(
            reverse('registrations:cancel', args=[past.pk]),
            follow=True,
        )
        self.assertRedirects(post_resp, reverse('events:detail', args=[past.pk]))
        reg.refresh_from_db()
        self.assertEqual(reg.status, Registration.Status.ACTIVE)

