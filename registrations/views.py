from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from events.models import Event

from .models import Registration
from .services import (
    AlreadyRegistered,
    EventClosed,
    EventFull,
    OwnEventError,
    RegistrationNotFound,
    cancel_registration,
    register_user,
)


def _safe_next_url(request):
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return ''


@login_required
@require_POST
def register(request, pk):
    event = get_object_or_404(Event, pk=pk)
    try:
        register_user(request.user, event)
    except AlreadyRegistered as exc:
        messages.info(request, str(exc))
    except (EventFull, EventClosed, OwnEventError) as exc:
        messages.warning(request, str(exc))
    else:
        messages.success(request, f'You are registered for "{event.title}".')

    return redirect('events:detail', pk=event.pk)


@login_required
def cancel(request, pk):
    event = get_object_or_404(Event, pk=pk)
    next_url = _safe_next_url(request)

    if request.method == 'POST':
        try:
            cancel_registration(request.user, event)
        except RegistrationNotFound as exc:
            raise Http404(str(exc)) from exc
        except EventClosed as exc:
            messages.warning(request, str(exc))
            return redirect('events:detail', pk=event.pk)

        messages.success(
            request,
            f'Your registration for "{event.title}" has been cancelled.',
        )
        return redirect(next_url or reverse('events:detail', args=[event.pk]))

    registration = get_object_or_404(
        Registration,
        user=request.user,
        event=event,
        status=Registration.Status.ACTIVE,
    )
    if event.is_past:
        messages.warning(
            request,
            'Registrations cannot be cancelled after an event has started.',
        )
        return redirect('events:detail', pk=event.pk)

    return render(
        request,
        'registrations/confirm_cancel.html',
        {'event': event, 'registration': registration, 'next': next_url},
    )


@login_required
def my_registrations(request):
    now = timezone.now()
    active_regs = (
        Registration.objects.select_related('event', 'event__organiser')
        .filter(user=request.user, status=Registration.Status.ACTIVE)
        .order_by('event__start_datetime')
    )
    upcoming_registrations = [r for r in active_regs if r.event.start_datetime > now]
    past_registrations = [r for r in active_regs if r.event.start_datetime <= now]
    past_registrations.reverse()

    return render(
        request,
        'registrations/my_registrations.html',
        {
            'upcoming_registrations': upcoming_registrations,
            'past_registrations': past_registrations,
        },
    )
