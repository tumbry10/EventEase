from datetime import datetime

from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone
from PIL import Image

from accounts.forms import BootstrapFormMixin

from .models import MAX_EVENT_CAPACITY, Event

MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_IMAGE_DIMENSION = 4096
ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG'}
MAX_DESCRIPTION_LENGTH = 5000
MAX_YEARS_AHEAD = 5
MAX_SEARCH_LENGTH = 100


def _add_years(source_date, years):
    """Return ``source_date`` shifted forward by ``years``, clamping Feb 29 to Feb 28."""
    try:
        return source_date.replace(year=source_date.year + years)
    except ValueError:
        return source_date.replace(year=source_date.year + years, day=28)


class EventFilterForm(forms.Form):
    """Validate public event listing search and date filter query parameters."""

    q = forms.CharField(
        required=False,
        max_length=MAX_SEARCH_LENGTH,
        error_messages={
            'max_length': f'Search keyword must be {MAX_SEARCH_LENGTH} characters or fewer.',
        },
    )
    date = forms.DateField(
        required=False,
        input_formats=['%Y-%m-%d'],
        error_messages={'invalid': 'Enter a valid date (YYYY-MM-DD).'},
    )


class EventForm(BootstrapFormMixin, forms.ModelForm):
    """Create or edit an event without exposing server-controlled fields."""

    start_date = forms.DateField(
        label='Date',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    start_time = forms.TimeField(
        label='Time',
        widget=forms.TimeInput(attrs={'type': 'time'}),
    )

    class Meta:
        model = Event
        fields = ('title', 'description', 'location', 'capacity', 'image')
        widgets = {
            'description': forms.Textarea(
                attrs={'rows': 5, 'maxlength': MAX_DESCRIPTION_LENGTH}
            ),
            'capacity': forms.NumberInput(attrs={'min': 1, 'max': MAX_EVENT_CAPACITY}),
            'image': forms.ClearableFileInput(attrs={'accept': 'image/jpeg,image/png'}),
        }
        help_texts = {
            'description': '10 to 5,000 characters.',
            'capacity': (
                f'Between 1 and {MAX_EVENT_CAPACITY:,}. '
                'Capacity cannot be set below current registrations.'
            ),
            'image': (
                f'Optional. JPEG or PNG, up to 2 MB and '
                f'{MAX_IMAGE_DIMENSION}x{MAX_IMAGE_DIMENSION} px.'
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['title'].widget.attrs['minlength'] = 3
        self.fields['description'].widget.attrs['minlength'] = 10
        self.fields['location'].widget.attrs['minlength'] = 2

        today = timezone.localdate()
        max_date = _add_years(today, MAX_YEARS_AHEAD)
        self.fields['start_date'].widget.attrs['max'] = max_date.isoformat()

        is_existing = bool(self.instance and self.instance.pk)
        if is_existing and self.instance.start_datetime:
            local_dt = timezone.localtime(self.instance.start_datetime)
            self.fields['start_date'].initial = local_dt.date()
            self.fields['start_time'].initial = local_dt.time().replace(
                second=0, microsecond=0
            )
            if not self.instance.is_past:
                self.fields['start_date'].widget.attrs['min'] = today.isoformat()
            min_capacity = max(1, self.instance.active_count)
            self.fields['capacity'].widget.attrs['min'] = min_capacity
        else:
            self.fields['start_date'].widget.attrs['min'] = today.isoformat()

        self.order_fields(
            ['title', 'description', 'start_date', 'start_time', 'location', 'capacity', 'image']
        )
        self._apply_bootstrap_classes()

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if len(title) < 3:
            raise forms.ValidationError('Title must be at least 3 characters long.')
        if not any(ch.isalnum() for ch in title):
            raise forms.ValidationError('Title must include letters or numbers.')
        return title

    def clean_description(self):
        description = self.cleaned_data['description'].strip()
        if len(description) < 10:
            raise forms.ValidationError('Description must be at least 10 characters long.')
        if len(description) > MAX_DESCRIPTION_LENGTH:
            raise forms.ValidationError(
                f'Description must be {MAX_DESCRIPTION_LENGTH:,} characters or fewer.'
            )
        return description

    def clean_location(self):
        location = self.cleaned_data['location'].strip()
        if len(location) < 2:
            raise forms.ValidationError('Location must be at least 2 characters long.')
        if not any(ch.isalnum() for ch in location):
            raise forms.ValidationError('Location must include letters or numbers.')
        return location

    def clean_capacity(self):
        capacity = self.cleaned_data.get('capacity')
        if capacity is None:
            return capacity
        if capacity < 1:
            raise forms.ValidationError('Capacity must be at least 1.')
        if capacity > MAX_EVENT_CAPACITY:
            raise forms.ValidationError(
                f'Capacity cannot exceed {MAX_EVENT_CAPACITY:,}.'
            )
        if self.instance and self.instance.pk:
            active = self.instance.active_count
            if capacity < active:
                raise forms.ValidationError(
                    f'Capacity cannot be lower than the {active} active '
                    f'registration{"s" if active != 1 else ""}.'
                )
        return capacity

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if not image or not isinstance(image, UploadedFile):
            return image

        if image.size > MAX_IMAGE_BYTES:
            raise forms.ValidationError('Image file size must be 2 MB or less.')

        pil_image = getattr(image, 'image', None)
        if pil_image is not None:
            fmt = pil_image.format
            width, height = pil_image.size
        else:
            try:
                image.seek(0)
                with Image.open(image) as opened:
                    fmt = opened.format
                    width, height = opened.size
                image.seek(0)
            except (OSError, ValueError) as exc:
                raise forms.ValidationError('Upload a valid JPEG or PNG image.') from exc

        if fmt not in ALLOWED_IMAGE_FORMATS:
            raise forms.ValidationError('Only JPEG and PNG images are allowed.')

        if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
            raise forms.ValidationError(
                f'Image dimensions must be {MAX_IMAGE_DIMENSION}x{MAX_IMAGE_DIMENSION} '
                'pixels or smaller.'
            )

        return image

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        start_time = cleaned_data.get('start_time')

        if start_date and start_time:
            combined = datetime.combine(start_date, start_time)
            if timezone.is_naive(combined):
                combined = timezone.make_aware(combined, timezone.get_current_timezone())

            max_date = _add_years(timezone.localdate(), MAX_YEARS_AHEAD)
            if start_date > max_date:
                self.add_error(
                    'start_date',
                    f'Event date cannot be more than {MAX_YEARS_AHEAD} years in the future.',
                )
                return cleaned_data

            now = timezone.now()
            is_edit = bool(self.instance and self.instance.pk and self.instance.start_datetime)
            if not is_edit:
                if combined <= now:
                    self.add_error('start_date', 'Event date and time must be in the future.')
                else:
                    cleaned_data['start_datetime'] = combined
            else:
                existing_minute = timezone.localtime(self.instance.start_datetime).replace(
                    second=0, microsecond=0
                )
                date_changed = combined != existing_minute
                if combined <= now and (not self.instance.is_past or date_changed):
                    self.add_error('start_date', 'Event date and time must be in the future.')
                else:
                    cleaned_data['start_datetime'] = (
                        combined if date_changed else self.instance.start_datetime
                    )

        return cleaned_data

    def save(self, commit=True):
        event = super().save(commit=False)
        event.start_datetime = self.cleaned_data['start_datetime']
        if commit:
            event.save()
        return event

