from django.urls import path

from . import views

app_name = 'registrations'

urlpatterns = [
    path('events/<int:pk>/register/', views.register, name='register'),
    path('events/<int:pk>/cancel/', views.cancel, name='cancel'),
    path('my-registrations/', views.my_registrations, name='mine'),
]

