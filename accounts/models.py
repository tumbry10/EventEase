from django.conf import settings
from django.db import models


class Profile(models.Model):
    """Extra data for a user; holds the role chosen at sign-up."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    is_organiser = models.BooleanField(default=False)

    def __str__(self):
        role = 'organiser' if self.is_organiser else 'attendee'
        return f'{self.user.get_username()} ({role})'
