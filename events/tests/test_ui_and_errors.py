from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.tests.helpers import make_user
from events.tests.helpers import make_organiser


class ErrorPageTests(TestCase):
    @override_settings(DEBUG=False, ALLOWED_HOSTS=['testserver'])
    def test_custom_404_template_renders(self):
        response = self.client.get('/does-not-exist-anywhere/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        self.assertContains(response, 'Page not found', status_code=404)
        self.assertContains(response, reverse('events:list'), status_code=404)

    @override_settings(DEBUG=False, ALLOWED_HOSTS=['testserver'])
    def test_custom_403_template_renders_for_attendee_on_dashboard(self):
        attendee = make_user('attendee@example.com', organiser=False)
        self.client.force_login(attendee)
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, '403.html')
        self.assertContains(response, 'Access denied', status_code=403)
        self.assertContains(response, reverse('events:list'), status_code=403)


class AccessibilityAndPolishTests(TestCase):
    def test_base_template_has_favicon_and_skip_link(self):
        response = self.client.get(reverse('events:home'))
        self.assertContains(response, 'favicon.svg')
        self.assertContains(response, 'href="#main-content"')
        self.assertContains(response, 'id="main-content"')

    def test_navbar_marks_active_route_with_aria_current(self):
        response = self.client.get(reverse('events:list'))
        self.assertContains(response, 'aria-current="page"')

    def test_invalid_form_sets_aria_invalid_and_alert_role(self):
        organiser = make_organiser('org@example.com')
        self.client.force_login(organiser)
        response = self.client.post(reverse('dashboard:create'), {'title': ''})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'aria-invalid="true"')
        self.assertContains(response, 'role="alert"')


class DeploymentSettingsTests(TestCase):
    def test_pythonanywhere_static_media_and_proxy_settings(self):
        self.assertEqual(settings.STATIC_URL, '/static/')
        self.assertEqual(settings.MEDIA_URL, '/media/')
        self.assertEqual(
            settings.SECURE_PROXY_SSL_HEADER,
            ('HTTP_X_FORWARDED_PROTO', 'https'),
        )
        self.assertEqual(settings.SECURE_REFERRER_POLICY, 'same-origin')

