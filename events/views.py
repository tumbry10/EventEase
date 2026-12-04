from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from accounts.permissions import organiser_required

from .forms import EventForm
from .models import Event

EVENTS_PER_PAGE = 9


def home(request):
    upcoming_events = (
        Event.objects.select_related('organiser')
        .filter(start_datetime__gt=timezone.now())[:3]
    )
    return render(request, 'events/home.html', {'upcoming_events': upcoming_events})


def event_list(request):
    queryset = Event.objects.select_related('organiser').filter(
        start_datetime__gt=timezone.now()
    )

    q = request.GET.get('q', '').strip()
    date_str = request.GET.get('date', '').strip()
    invalid_date = False

    if q:
        queryset = queryset.filter(
            Q(title__icontains=q)
            | Q(description__icontains=q)
            | Q(location__icontains=q)
        )

    if date_str:
        parsed_date = parse_date(date_str)
        if parsed_date is not None:
            queryset = queryset.filter(start_datetime__date__gte=parsed_date)
        else:
            invalid_date = True

    paginator = Paginator(queryset, EVENTS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    query_params = request.GET.copy()
    query_params.pop('page', None)

    context = {
        'page_obj': page_obj,
        'q': q,
        'date_str': date_str,
        'invalid_date': invalid_date,
        'query_string': query_params.urlencode(),
    }
    return render(request, 'events/list.html', context)


def event_detail(request, pk):
    event = get_object_or_404(Event.objects.select_related('organiser'), pk=pk)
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
    events = Event.objects.filter(organiser=request.user).order_by('-start_datetime')
    return render(request, 'events/dashboard.html', {'events': events})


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
    event = get_object_or_404(Event, pk=pk, organiser=request.user)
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
    event = get_object_or_404(Event, pk=pk, organiser=request.user)
    if request.method == 'POST':
        title = event.title
        event.delete()
        messages.success(request, f'Event "{title}" deleted.')
        return redirect('dashboard:home')

    return render(request, 'events/confirm_delete.html', {'event': event})
