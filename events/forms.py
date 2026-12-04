from datetime import datetime

from django import forms
from django.core.files.uploadedfile import UploadedFile
from django.utils import timezone
from PIL import Image

from accounts.forms import BootstrapFormMixin

from .models import Event

MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB
ALLOWED_IMAGE_FORMATS = {'JPEG', 'PNG'}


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
            'description': forms.Textarea(attrs={'rows': 5}),
            'capacity': forms.NumberInput(attrs={'min': 1}),
            'image': forms.ClearableFileInput(attrs={'accept': 'image/jpeg,image/png'}),
        }
        help_texts = {
            'capacity': 'Capacity cannot be set below current registrations.',
            'image': 'Optional. JPEG or PNG, up to 2 MB.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.start_datetime:
            local_dt = timezone.localtime(self.instance.start_datetime)
            self.fields['start_date'].initial = local_dt.date()
            self.fields['start_time'].initial = local_dt.time().replace(
                second=0, microsecond=0
            )
        self.order_fields(
            ['title', 'description', 'start_date', 'start_time', 'location', 'capacity', 'image']
        )
        self._apply_bootstrap_classes()

    def clean_title(self):
        return self.cleaned_data['title'].strip()

    def clean_location(self):
        return self.cleaned_data['location'].strip()

    def clean_capacity(self):
        capacity = self.cleaned_data.get('capacity')
        if capacity is None:
            return capacity
        if capacity < 1:
            raise forms.ValidationError('Capacity must be at least 1.')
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
        else:
            image.seek(0)
            with Image.open(image) as opened:
                fmt = opened.format
            image.seek(0)

        if fmt not in ALLOWED_IMAGE_FORMATS:
            raise forms.ValidationError('Only JPEG and PNG images are allowed.')

        return image

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        start_time = cleaned_data.get('start_time')

        if start_date and start_time:
            combined = datetime.combine(start_date, start_time)
            if timezone.is_naive(combined):
                combined = timezone.make_aware(combined, timezone.get_current_timezone())

            if not (self.instance and self.instance.pk) and combined <= timezone.now():
                self.add_error('start_date', 'Event date and time must be in the future.')
            else:
                cleaned_data['start_datetime'] = combined

        return cleaned_data

    def save(self, commit=True):
        event = super().save(commit=False)
        event.start_datetime = self.cleaned_data['start_datetime']
        if commit:
            event.save()
        return event

