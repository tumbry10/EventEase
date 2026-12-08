from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

MAX_EVENT_CAPACITY = 10000


class Event(models.Model):
    """A public event published by an organiser."""

    organiser = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='events',
    )
    title = models.CharField(max_length=150)
    description = models.TextField()
    location = models.CharField(max_length=200)
    start_datetime = models.DateTimeField()
    capacity = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(MAX_EVENT_CAPACITY)]
    )
    image = models.ImageField(upload_to='events/', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['start_datetime']

    def __str__(self):
        return self.title

    @property
    def active_count(self):
        """Number of active registrations, using an annotation when available."""
        annotated = getattr(self, '_active_count', None)
        if annotated is not None:
            return annotated
        if hasattr(self, 'registrations'):
            return self.registrations.filter(status='active').count()
        return 0

    @property
    def spaces_remaining(self):
        return max(self.capacity - self.active_count, 0)

    @property
    def is_full(self):
        return self.active_count >= self.capacity

    @property
    def is_past(self):
        return self.start_datetime <= timezone.now()

    @property
    def fill_rate(self):
        if not self.capacity:
            return 0
        return round((self.active_count / self.capacity) * 100)
