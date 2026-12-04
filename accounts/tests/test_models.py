from django.db import IntegrityError
from django.test import TestCase

from accounts.models import Profile

from .helpers import make_user


class ProfileModelTests(TestCase):
    def test_str_shows_username_and_role(self):
        attendee = make_user('a@example.com', organiser=False)
        organiser = make_user('o@example.com', organiser=True)
        self.assertEqual(str(attendee.profile), 'a@example.com (attendee)')
        self.assertEqual(str(organiser.profile), 'o@example.com (organiser)')

    def test_default_is_attendee(self):
        user = make_user()
        profile = Profile.objects.create(user=user)
        self.assertFalse(profile.is_organiser)

    def test_one_profile_per_user(self):
        user = make_user(organiser=False)
        with self.assertRaises(IntegrityError):
            Profile.objects.create(user=user)

    def test_profile_deleted_with_user(self):
        user = make_user(organiser=True)
        user.delete()
        self.assertFalse(Profile.objects.exists())

