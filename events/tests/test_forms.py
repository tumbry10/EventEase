import io
import shutil
import tempfile
from datetime import timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from events.forms import EventForm

from .helpers import make_event, make_organiser


def make_image_file(fmt='PNG', name='event.png', content_type='image/png', size=(100, 100)):
    buf = io.BytesIO()
    Image.new('RGB', size, color='#336699').save(buf, format=fmt)
    return SimpleUploadedFile(name, buf.getvalue(), content_type=content_type)


def valid_event_data(**overrides):
    future = timezone.localtime(timezone.now() + timedelta(days=5))
    data = {
        'title': 'Community Python Meetup',
        'description': 'Monthly meetup for local Python developers.',
        'start_date': future.date().isoformat(),
        'start_time': future.strftime('%H:%M'),
        'location': 'Harare Hub',
        'capacity': 30,
    }
    data.update(overrides)
    return data


class EventFormTests(TestCase):
    def setUp(self):
        self.organiser = make_organiser()
        self.media_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.media_dir, ignore_errors=True)

    def test_organiser_field_is_not_exposed(self):
        form = EventForm()
        self.assertNotIn('organiser', form.fields)

    def test_valid_create_builds_aware_start_datetime(self):
        form = EventForm(data=valid_event_data())
        self.assertTrue(form.is_valid(), form.errors)
        event = form.save(commit=False)
        event.organiser = self.organiser
        event.save()
        self.assertTrue(timezone.is_aware(event.start_datetime))
        self.assertEqual(event.title, 'Community Python Meetup')
        self.assertEqual(event.capacity, 30)

    def test_past_start_datetime_rejected_on_create(self):
        past = timezone.localtime(timezone.now() - timedelta(days=1))
        form = EventForm(
            data=valid_event_data(
                start_date=past.date().isoformat(),
                start_time=past.strftime('%H:%M'),
            )
        )
        self.assertFalse(form.is_valid())
        self.assertIn('start_date', form.errors)

    def test_capacity_zero_rejected(self):
        form = EventForm(data=valid_event_data(capacity=0))
        self.assertFalse(form.is_valid())
        self.assertIn('capacity', form.errors)

    def test_edit_rejects_capacity_below_active_registrations(self):
        event = make_event(self.organiser, capacity=20)
        event._active_count = 8
        form = EventForm(data=valid_event_data(capacity=5), instance=event)
        self.assertFalse(form.is_valid())
        self.assertIn('capacity', form.errors)

    def test_edit_allows_capacity_equal_to_active_registrations(self):
        event = make_event(self.organiser, capacity=20)
        event._active_count = 8
        form = EventForm(data=valid_event_data(capacity=8), instance=event)
        self.assertTrue(form.is_valid(), form.errors)

    def test_edit_form_prepopulates_date_and_time(self):
        event = make_event(self.organiser, days=7)
        local_dt = timezone.localtime(event.start_datetime)
        form = EventForm(instance=event)
        self.assertEqual(form.fields['start_date'].initial, local_dt.date())
        self.assertEqual(
            form.fields['start_time'].initial,
            local_dt.time().replace(second=0, microsecond=0),
        )

    def test_accepts_valid_png_and_jpeg_images(self):
        with override_settings(MEDIA_ROOT=self.media_dir):
            png_form = EventForm(
                data=valid_event_data(),
                files={'image': make_image_file('PNG', 'ok.png', 'image/png')},
            )
            self.assertTrue(png_form.is_valid(), png_form.errors)

            jpg_form = EventForm(
                data=valid_event_data(),
                files={'image': make_image_file('JPEG', 'ok.jpg', 'image/jpeg')},
            )
            self.assertTrue(jpg_form.is_valid(), jpg_form.errors)

    def test_rejects_gif_image(self):
        gif = make_image_file('GIF', 'anim.gif', 'image/gif')
        form = EventForm(data=valid_event_data(), files={'image': gif})
        self.assertFalse(form.is_valid())
        self.assertIn('image', form.errors)

    def test_rejects_image_larger_than_2mb(self):
        img = make_image_file('PNG', 'big.png', 'image/png')
        img.size = (2 * 1024 * 1024) + 1
        form = EventForm(data=valid_event_data(), files={'image': img})
        self.assertFalse(form.is_valid())
        self.assertIn('image', form.errors)

