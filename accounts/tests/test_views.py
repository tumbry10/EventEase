from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .helpers import PASSWORD, make_user, signup_data

User = get_user_model()


class SignUpViewTests(TestCase):
    url = reverse('accounts:signup')

    def test_get_renders_signup_form_only(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/signup.html')
        self.assertContains(response, 'Create an account')
        self.assertNotContains(response, 'id="login-heading"')
        self.assertContains(response, reverse('accounts:login'))

    def test_post_host_creates_user_logs_in_and_redirects_to_dashboard(self):
        response = self.client.post(self.url, signup_data(role='host'))
        self.assertRedirects(response, reverse('dashboard:home'))
        user = User.objects.get(email='tariro@example.com')
        self.assertTrue(user.profile.is_organiser)
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_post_attendee_redirects_to_event_list(self):
        response = self.client.post(self.url, signup_data(role='attend'))
        self.assertRedirects(response, reverse('events:list'))

    def test_welcome_message_shown(self):
        response = self.client.post(self.url, signup_data(), follow=True)
        self.assertContains(response, 'Welcome to EventEase, Tariro.')

    def test_invalid_post_shows_errors_and_creates_nothing(self):
        response = self.client.post(self.url, signup_data(password2='mismatch'))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.exists())
        self.assertContains(response, 'is-invalid')

    def test_safe_next_is_honoured(self):
        response = self.client.post(f'{self.url}?next=/some/page/', signup_data())
        self.assertRedirects(response, '/some/page/', fetch_redirect_response=False)

    def test_unsafe_next_is_ignored(self):
        response = self.client.post(f'{self.url}?next=https://evil.example/', signup_data())
        self.assertRedirects(response, reverse('events:list'))

    def test_authenticated_user_is_redirected_away(self):
        self.client.force_login(make_user(organiser=False))
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('events:list'))


class LoginLogoutViewTests(TestCase):
    login_url = reverse('accounts:login')
    logout_url = reverse('accounts:logout')

    def setUp(self):
        self.user = make_user('tariro@example.com', organiser=False, first_name='Tariro')

    def test_get_renders_login_form_only(self):
        response = self.client.get(self.login_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/login.html')
        self.assertContains(response, 'id="login-heading"')
        self.assertNotContains(response, 'Create an account')
        self.assertContains(response, reverse('accounts:signup'))

    def test_login_with_email_redirects_and_greets(self):
        response = self.client.post(
            self.login_url, {'username': 'TARIRO@example.com', 'password': PASSWORD}, follow=True
        )
        self.assertRedirects(response, reverse('events:list'))
        self.assertContains(response, 'Welcome back, Tariro.')
        self.assertTrue(response.context['user'].is_authenticated)

    def test_login_honours_next(self):
        response = self.client.post(
            f'{self.login_url}?next=/some/page/',
            {'username': 'tariro@example.com', 'password': PASSWORD},
        )
        self.assertRedirects(response, '/some/page/', fetch_redirect_response=False)

    def test_bad_credentials_show_error(self):
        response = self.client.post(
            self.login_url, {'username': 'tariro@example.com', 'password': 'wrong'}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Enter a correct email and password.')

    def test_authenticated_user_is_redirected_from_login(self):
        self.client.force_login(self.user)
        response = self.client.get(self.login_url)
        self.assertRedirects(response, reverse('events:list'))

    def test_logout_via_post(self):
        self.client.force_login(self.user)
        response = self.client.post(self.logout_url, follow=True)
        self.assertRedirects(response, reverse('events:list'))
        self.assertFalse(response.context['user'].is_authenticated)
        self.assertContains(response, 'You have been logged out.')

    def test_logout_via_get_not_allowed(self):
        self.client.force_login(self.user)
        response = self.client.get(self.logout_url)
        self.assertEqual(response.status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)


class NavbarTests(TestCase):
    home = reverse('events:home')

    def test_visitor_sees_events_login_and_signup(self):
        response = self.client.get(self.home)
        self.assertContains(response, reverse('events:list'))
        self.assertContains(response, reverse('accounts:login'))
        self.assertContains(response, reverse('accounts:signup'))
        self.assertNotContains(response, 'Log out')
        self.assertNotContains(response, 'id="userMenuButton"')

    def test_attendee_sees_user_dropdown_initials_and_logout(self):
        self.client.force_login(make_user(organiser=False, first_name='Rudo', last_name='Moyo'))
        response = self.client.get(self.home)
        self.assertContains(response, 'id="userMenuButton"')
        self.assertContains(response, '>RM</span>')
        self.assertContains(response, 'Rudo Moyo')
        self.assertContains(response, reverse('registrations:mine'))
        self.assertContains(response, 'Log out')
        self.assertNotContains(response, 'Organiser</span>')
        self.assertNotContains(response, reverse('dashboard:home'))
        self.assertNotContains(response, reverse('accounts:signup'))

    def test_initials_fallback_to_username_when_names_blank(self):
        self.client.force_login(make_user('tariro@example.com', organiser=False, first_name='', last_name=''))
        response = self.client.get(self.home)
        self.assertContains(response, '>T</span>')

    def test_organiser_sees_badge_and_dashboard_links_in_dropdown(self):
        self.client.force_login(make_user(organiser=True))
        response = self.client.get(self.home)
        self.assertContains(response, 'id="userMenuButton"')
        self.assertContains(response, 'Organiser</span>')
        self.assertContains(response, reverse('dashboard:home'))
        self.assertContains(response, reverse('dashboard:create'))

    def test_dropdown_marks_active_route_with_aria_current(self):
        self.client.force_login(make_user(organiser=True))
        response = self.client.get(reverse('dashboard:home'))
        self.assertContains(response, 'class="dropdown-item d-flex align-items-center gap-2 active"')
        self.assertContains(response, 'aria-current="page"')

    def test_user_without_profile_renders(self):
        self.client.force_login(make_user(organiser=None))
        response = self.client.get(self.home)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="userMenuButton"')
        self.assertContains(response, 'Log out')

