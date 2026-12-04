from django.contrib import admin

from .models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'organiser', 'start_datetime', 'location', 'capacity')
    list_filter = ('start_datetime',)
    search_fields = ('title', 'location', 'organiser__email', 'organiser__first_name')
    date_hierarchy = 'start_datetime'
