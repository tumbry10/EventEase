from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard, name='home'),
    path('events/new/', views.event_create, name='create'),
    path('events/<int:pk>/edit/', views.event_edit, name='edit'),
    path('events/<int:pk>/delete/', views.event_delete, name='delete'),
    path('events/<int:pk>/attendees/', views.event_attendees, name='attendees'),
]

