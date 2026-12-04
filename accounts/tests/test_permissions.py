from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase

from accounts.permissions import is_organiser, organiser_required

from .helpers import make_user


@login_required
@organiser_required
def organiser_only_view(request):
    return HttpResponse('ok')


class IsOrganiserTests(TestCase):
    def test_anonymous_is_not_organiser(self):
        self.assertFalse(is_organiser(AnonymousUser()))

    def test_attendee_is_not_organiser(self):
        self.assertFalse(is_organiser(make_user(organiser=False)))

    def test_user_without_profile_is_not_organiser(self):
        self.assertFalse(is_organiser(make_user(organiser=None)))

    def test_organiser_is_organiser(self):
        self.assertTrue(is_organiser(make_user(organiser=True)))


class OrganiserRequiredTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def _call(self, user):
        request = self.factory.get('/dashboard/')
        request.user = user
        return organiser_only_view(request)

    def test_visitor_redirected_to_login(self):
        response = self._call(AnonymousUser())
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)
        self.assertIn('next=/dashboard/', response.url)

    def test_attendee_gets_403(self):
        with self.assertRaises(PermissionDenied):
            self._call(make_user(organiser=False))

    def test_user_without_profile_gets_403(self):
        with self.assertRaises(PermissionDenied):
            self._call(make_user(organiser=None))

    def test_organiser_allowed(self):
        response = self._call(make_user(organiser=True))
        self.assertEqual(response.status_code, 200)

    def test_decorator_preserves_view_name(self):
        self.assertEqual(organiser_only_view.__name__, 'organiser_only_view')

