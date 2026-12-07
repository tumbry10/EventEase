from datetime import timedelta

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Profile
from events.models import Event

User = get_user_model()

DEMO_PASSWORD = 'DemoPassword123!'

DEMO_USERS = [
    ('tariro@eventease.local', 'Tariro', 'Moyo', True),
    ('rudo@eventease.local', 'Rudo', 'Chari', False),
    ('tendai@eventease.local', 'Tendai', 'Ncube', False),
    ('chido@eventease.local', 'Chido', 'Dube', False),
]

UPCOMING_EVENTS = [
    (
        'Community Python Workshop',
        'Hands-on introduction to Python scripting and web automation for beginners. Bring a laptop.',
        'Harare Innovation Hub, Room 2',
        2,
        10,
        25,
    ),
    (
        'Small Business Bookkeeping Clinic',
        'Practical session on tracking expenses, invoicing and preparing monthly financial summaries.',
        'Avondale Community Centre',
        4,
        14,
        20,
    ),
    (
        'Weekend Photography Walk',
        'Guided outdoor walk focusing on natural light, street portraits and composition tips.',
        'Harare Gardens Main Gate',
        6,
        9,
        15,
    ),
    (
        'UI Design Critique Night',
        'Share wireframes or prototypes and get constructive feedback from fellow designers and developers.',
        'Eastgate Co-working Lounge',
        9,
        17,
        30,
    ),
    (
        'Django Fundamentals Bootcamp',
        'Build a complete server-rendered web app from scratch with models, views, templates and tests.',
        'Harare Innovation Hub, Hall A',
        12,
        9,
        40,
    ),
    (
        'Local Makers Market Briefing',
        'Preparation meeting for craft stallholders covering layout, setup times and visitor flow.',
        'Borrowdale Village Hall',
        15,
        11,
        35,
    ),
    (
        'Public Speaking Practice Circle',
        'Friendly evening club where attendees deliver five-minute talks and receive supportive notes.',
        'Mount Pleasant Library',
        19,
        18,
        18,
    ),
    (
        'Intro to Data Visualisation',
        'Learn how to turn messy spreadsheets into clear charts for reports and presentations.',
        'Harare Innovation Hub, Room 1',
        23,
        13,
        25,
    ),
    (
        'Community Garden Planting Day',
        'Seasonal bed preparation, composting demo and seedling swap for neighbourhood growers.',
        'Greendale Community Plot',
        27,
        8,
        30,
    ),
    (
        'Freelance Contracts Q&A',
        'Plain-English walkthrough of project scopes, milestone schedules and client onboarding.',
        'Eastgate Co-working Lounge',
        33,
        16,
        22,
    ),
    (
        'Monthly Product Builders Meetup',
        'Lightning talks and open networking for indie makers, engineers and community organisers.',
        'Harare Innovation Hub, Hall A',
        40,
        17,
        50,
    ),
]

PAST_EVENTS = [
    (
        'Autumn Career CV Review',
        'One-on-one portfolio and CV feedback session with local hiring managers.',
        'Avondale Community Centre',
        -5,
        14,
        20,
    ),
    (
        'Open Source First Contributions',
        'Guided workshop on reading issues, writing tests and submitting your first pull request.',
        'Harare Innovation Hub, Room 2',
        -14,
        10,
        25,
    ),
]


class Command(BaseCommand):
    help = 'Seed idempotent demo users (organiser + attendees) and sample events.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--refresh-dates',
            action='store_true',
            help='Reset seeded demo event dates relative to now without duplicating records.',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        refresh_dates = options['refresh_dates']
        organiser = None
        users_created = 0

        for email, first_name, last_name, is_organiser in DEMO_USERS:
            user, created = User.objects.get_or_create(
                username=email,
                defaults={
                    'email': email,
                    'first_name': first_name,
                    'last_name': last_name,
                },
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save()
                users_created += 1

            Profile.objects.update_or_create(
                user=user,
                defaults={'is_organiser': is_organiser},
            )
            if is_organiser and organiser is None:
                organiser = user

        now = timezone.now().replace(minute=0, second=0, microsecond=0)
        events_created = 0
        events_refreshed = 0

        events_by_title = {}
        for title, description, location, day_offset, hour, capacity in (
            UPCOMING_EVENTS + PAST_EVENTS
        ):
            start_dt = (now + timedelta(days=day_offset)).replace(hour=hour)
            event, created = Event.objects.get_or_create(
                organiser=organiser,
                title=title,
                defaults={
                    'description': description,
                    'location': location,
                    'start_datetime': start_dt,
                    'capacity': capacity,
                },
            )
            events_by_title[title] = event
            if created:
                events_created += 1
            elif refresh_dates:
                event.start_datetime = start_dt
                event.save(update_fields=['start_datetime'])
                events_refreshed += 1

        Registration = apps.get_model('registrations', 'Registration')
        attendees = {
            u.email: u
            for u in User.objects.filter(
                email__in=[
                    'rudo@eventease.local',
                    'tendai@eventease.local',
                    'chido@eventease.local',
                ]
            )
        }
        sample_regs = [
            ('rudo@eventease.local', 'Community Python Workshop', 'active'),
            ('tendai@eventease.local', 'Community Python Workshop', 'active'),
            ('chido@eventease.local', 'Community Python Workshop', 'cancelled'),
            ('rudo@eventease.local', 'Small Business Bookkeeping Clinic', 'active'),
            ('tendai@eventease.local', 'Django Fundamentals Bootcamp', 'active'),
            ('rudo@eventease.local', 'Autumn Career CV Review', 'active'),
        ]
        regs_created = 0
        for email, title, status in sample_regs:
            user = attendees.get(email)
            event = events_by_title.get(title)
            if user and event:
                defaults = {'status': status}
                if status == 'cancelled':
                    defaults['cancelled_at'] = now - timedelta(hours=6)
                _, created = Registration.objects.get_or_create(
                    user=user,
                    event=event,
                    defaults=defaults,
                )
                if created:
                    regs_created += 1

        refresh_note = f', {events_refreshed} event date(s) refreshed' if refresh_dates else ''
        self.stdout.write(
            self.style.SUCCESS(
                f'Demo seed complete: {users_created} user(s) created, '
                f'{events_created} event(s) created, {regs_created} registration(s) created'
                f'{refresh_note}. '
                f'Demo organiser: tariro@eventease.local / {DEMO_PASSWORD}'
            )
        )

