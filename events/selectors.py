from django.db.models import Count, Q

from .models import Event


def with_active_counts(queryset):
    """Annotate an Event queryset with active registration counts to avoid N+1 queries."""
    return queryset.annotate(
        _active_count=Count(
            'registrations',
            filter=Q(registrations__status='active'),
        )
    ).order_by('start_datetime')


def organiser_events_with_counts(user):
    """Return an organiser's events annotated with active registration counts."""
    return with_active_counts(Event.objects.filter(organiser=user)).order_by(
        '-start_datetime'
    )


def organiser_summary(user, events=None):
    """Compute aggregate statistics across all events owned by ``user``."""
    event_list = list(events) if events is not None else list(organiser_events_with_counts(user))
    event_count = len(event_list)
    total_registered = sum(e.active_count for e in event_list)
    total_capacity = sum(e.capacity for e in event_list)
    total_remaining = sum(e.spaces_remaining for e in event_list)
    overall_fill_rate = (
        round((total_registered / total_capacity) * 100) if total_capacity else 0
    )
    return {
        'event_count': event_count,
        'total_registered': total_registered,
        'total_capacity': total_capacity,
        'total_remaining': total_remaining,
        'overall_fill_rate': overall_fill_rate,
    }


def event_stats(event):
    """Compute registration statistics for a single event in one aggregate query."""
    counts = event.registrations.aggregate(
        registered=Count('id', filter=Q(status='active')),
        cancelled=Count('id', filter=Q(status='cancelled')),
    )
    registered = counts['registered'] or 0
    cancelled = counts['cancelled'] or 0
    remaining = max(event.capacity - registered, 0)
    fill_rate = round((registered / event.capacity) * 100) if event.capacity else 0
    return {
        'registered': registered,
        'capacity': event.capacity,
        'remaining': remaining,
        'cancelled': cancelled,
        'fill_rate': fill_rate,
    }

