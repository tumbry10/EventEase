from django.contrib.auth import get_user_model

from accounts.models import Profile

User = get_user_model()

PASSWORD = 'Str0ng-Pass-123!'


def make_user(email='user@example.com', organiser=None, first_name='Test', last_name='User'):
    """Create a user; ``organiser`` True/False adds a Profile, None leaves it out."""
    user = User.objects.create_user(
        username=email,
        email=email,
        password=PASSWORD,
        first_name=first_name,
        last_name=last_name,
    )
    if organiser is not None:
        Profile.objects.create(user=user, is_organiser=organiser)
    return user


def signup_data(**overrides):
    data = {
        'first_name': 'Tariro',
        'last_name': 'Moyo',
        'email': 'tariro@example.com',
        'password1': PASSWORD,
        'password2': PASSWORD,
        'role': 'attend',
    }
    data.update(overrides)
    return data

