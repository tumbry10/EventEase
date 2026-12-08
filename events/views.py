from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.permissions import organiser_required

from .forms import EventFilterForm, EventForm
from .models import Event
from .selectors import (
    event_stats,
    organiser_events_with_counts,
    organiser_summary,
    with_active_counts,
)

EVENTS_PER_PAGE = 9
ATTENDEES_PER_PAGE = 20


def home(request):
    upcoming_events = with_active_counts(
        Event.objects.select_related('organiser').filter(start_datetime__gt=timezone.now())
    )[:3]
    return render(request, 'events/home.html', {'upcoming_events': upcoming_events})


def event_list(request):
    queryset = with_active_counts(
        Event.objects.select_related('organiser').filter(start_datetime__gt=timezone.now())
    )

    filter_form = EventFilterForm(request.GET or None)
    if filter_form.is_bound:
        filter_form.is_valid()
        valid_q = filter_form.cleaned_data.get('q', '')
        parsed_date = filter_form.cleaned_data.get('date')
    else:
        valid_q = ''
        parsed_date = None

    q = request.GET.get('q', '').strip()
    date_str = request.GET.get('date', '').strip()
    invalid_date = 'date' in filter_form.errors

    if valid_q:
        queryset = queryset.filter(
            Q(title__icontains=valid_q)
            | Q(description__icontains=valid_q)
            | Q(location__icontains=valid_q)
        )

    if parsed_date is not None:
        queryset = queryset.filter(start_datetime__date__gte=parsed_date)

    paginator = Paginator(queryset, EVENTS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    query_params = request.GET.copy()
    query_params.pop('page', None)

    context = {
        'page_obj': page_obj,
        'filter_form': filter_form,
        'q': q,
        'date_str': date_str,
        'invalid_date': invalid_date,
        'query_string': query_params.urlencode(),
    }
    return render(request, 'events/list.html', context)


def event_detail(request, pk):
    event = get_object_or_404(
        with_active_counts(Event.objects.select_related('organiser')),
        pk=pk,
    )
    is_registered = False
    if request.user.is_authenticated:
        is_registered = event.registrations.filter(
            user=request.user,
            status='active',
        ).exists()
    return render(
        request,
        'events/detail.html',
        {'event': event, 'is_registered': is_registered},
    )


@login_required
@organiser_required
def dashboard(request):
    events = list(organiser_events_with_counts(request.user))
    summary = organiser_summary(request.user, events=events)
    return render(
        request,
        'events/dashboard.html',
        {'events': events, 'summary': summary},
    )


@login_required
@organiser_required
def event_create(request):
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.organiser = request.user
            event.save()
            messages.success(request, f'Event "{event.title}" created.')
            return redirect('dashboard:home')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = EventForm()

    return render(
        request,
        'events/form.html',
        {'form': form, 'page_heading': 'Create event', 'submit_label': 'Save event'},
    )


@login_required
@organiser_required
def event_edit(request, pk):
    event = get_object_or_404(
        with_active_counts(Event.objects.filter(organiser=request.user)),
        pk=pk,
    )
    if request.method == 'POST':
        form = EventForm(request.POST, request.FILES, instance=event)
        if form.is_valid():
            event = form.save()
            messages.success(request, f'Event "{event.title}" updated.')
            return redirect('dashboard:home')
        messages.error(request, 'Please correct the errors below.')
    else:
        form = EventForm(instance=event)

    return render(
        request,
        'events/form.html',
        {
            'form': form,
            'event': event,
            'page_heading': 'Edit event',
            'submit_label': 'Save changes',
        },
    )


@login_required
@organiser_required
def event_delete(request, pk):
    event = get_object_or_404(
        with_active_counts(Event.objects.filter(organiser=request.user)),
        pk=pk,
    )
    if request.method == 'POST':
        title = event.title
        event.delete()
        messages.success(request, f'Event "{title}" deleted.')
        return redirect('dashboard:home')

    return render(request, 'events/confirm_delete.html', {'event': event})


@login_required
@organiser_required
def event_attendees(request, pk):
    event = get_object_or_404(Event, pk=pk, organiser=request.user)
    stats = event_stats(event)

    active_qs = (
        event.registrations.select_related('user')
        .filter(status='active')
        .order_by('created_at')
    )
    paginator = Paginator(active_qs, ATTENDEES_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    cancelled_registrations = (
        event.registrations.select_related('user')
        .filter(status='cancelled')
        .order_by('-cancelled_at')
    )

    return render(
        request,
        'events/attendees.html',
        {
            'event': event,
            'stats': stats,
            'page_obj': page_obj,
            'cancelled_registrations': cancelled_registrations,
        },
    )
