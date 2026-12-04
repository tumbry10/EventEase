from django.db import transaction
from django.utils import timezone

from events.models import Event

from .models import Registration


class RegistrationError(Exception):
    """Base exception for registration business-rule violations."""


class EventClosed(RegistrationError):
    """Raised when attempting to register or cancel after an event has started."""


class OwnEventError(RegistrationError):
    """Raised when an organiser attempts to register for their own event (BR-09)."""


class AlreadyRegistered(RegistrationError):
    """Raised when a user already holds an active registration for the event (BR-03)."""


class EventFull(RegistrationError):
    """Raised when active registrations have reached event capacity (BR-02)."""


class RegistrationNotFound(RegistrationError):
    """Raised when no active registration exists to cancel."""


def register_user(user, event):
    """Register ``user`` for ``event`` inside a transaction, enforcing all business rules.

    Reactivates an existing cancelled registration if one exists (BR-03).
    """
    with transaction.atomic():
        locked_event = Event.objects.select_for_update().get(pk=event.pk)

        if locked_event.is_past:
            raise EventClosed('This event has already started or ended.')

        if user == locked_event.organiser:
            raise OwnEventError('You cannot register for your own event.')

        existing = Registration.objects.filter(user=user, event=locked_event).first()
        if existing and existing.status == Registration.Status.ACTIVE:
            raise AlreadyRegistered('You are already registered for this event.')

        active_count = Registration.objects.filter(
            event=locked_event,
            status=Registration.Status.ACTIVE,
        ).count()
        if active_count >= locked_event.capacity:
            raise EventFull('This event is full.')

        if existing:
            existing.status = Registration.Status.ACTIVE
            existing.cancelled_at = None
            existing.save(update_fields=['status', 'cancelled_at'])
            return existing

        return Registration.objects.create(
            user=user,
            event=locked_event,
            status=Registration.Status.ACTIVE,
        )


def cancel_registration(user, event):
    """Cancel ``user``'s active registration for ``event`` inside a transaction.

    Keeps the record with ``status='cancelled'`` and sets ``cancelled_at`` (BR-04).
    """
    with transaction.atomic():
        locked_event = Event.objects.select_for_update().get(pk=event.pk)

        if locked_event.is_past:
            raise EventClosed('Registrations cannot be cancelled after an event has started.')

        registration = Registration.objects.filter(
            user=user,
            event=locked_event,
            status=Registration.Status.ACTIVE,
        ).first()
        if registration is None:
            raise RegistrationNotFound('No active registration found for this event.')

        registration.status = Registration.Status.CANCELLED
        registration.cancelled_at = timezone.now()
        registration.save(update_fields=['status', 'cancelled_at'])
        return registration

