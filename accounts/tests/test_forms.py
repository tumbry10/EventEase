from django.test import RequestFactory, TestCase

from accounts.forms import EmailAuthenticationForm, SignUpForm

from .helpers import PASSWORD, make_user, signup_data


class SignUpFormTests(TestCase):
    def test_attendee_signup_creates_user_and_profile(self):
        form = SignUpForm(data=signup_data())
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.username, 'tariro@example.com')
        self.assertEqual(user.email, 'tariro@example.com')
        self.assertEqual(user.first_name, 'Tariro')
        self.assertEqual(user.last_name, 'Moyo')
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.profile.is_organiser)

    def test_host_signup_creates_organiser_profile(self):
        form = SignUpForm(data=signup_data(role='host'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertTrue(form.save().profile.is_organiser)

    def test_email_is_normalised_to_lowercase(self):
        form = SignUpForm(data=signup_data(email='  Tariro@Example.COM '))
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.username, 'tariro@example.com')
        self.assertEqual(user.email, 'tariro@example.com')

    def test_duplicate_email_rejected_case_insensitive(self):
        make_user('tariro@example.com', organiser=False)
        form = SignUpForm(data=signup_data(email='TARIRO@example.com'))
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    def test_password_mismatch_rejected(self):
        form = SignUpForm(data=signup_data(password2='Different-Pass-456!'))
        self.assertFalse(form.is_valid())
        self.assertIn('password2', form.errors)

    def test_weak_password_rejected(self):
        form = SignUpForm(data=signup_data(password1='12345', password2='12345'))
        self.assertFalse(form.is_valid())
        self.assertIn('password2', form.errors)

    def test_required_fields(self):
        for field in ('first_name', 'last_name', 'email', 'role'):
            with self.subTest(field=field):
                form = SignUpForm(data=signup_data(**{field: ''}))
                self.assertFalse(form.is_valid())
                self.assertIn(field, form.errors)

    def test_invalid_role_rejected(self):
        form = SignUpForm(data=signup_data(role='admin'))
        self.assertFalse(form.is_valid())
        self.assertIn('role', form.errors)

    def test_invalid_field_gets_bootstrap_error_class(self):
        form = SignUpForm(data=signup_data(email='not-an-email'))
        form.is_valid()
        self.assertIn('is-invalid', form.fields['email'].widget.attrs['class'])

    def test_invalid_names_rejected(self):
        bad_names = ['A', '12345', 'Tariro99', '!!!', '---']
        for field in ('first_name', 'last_name'):
            for bad in bad_names:
                with self.subTest(field=field, value=bad):
                    form = SignUpForm(data=signup_data(**{field: bad}))
                    self.assertFalse(form.is_valid())
                    self.assertIn(field, form.errors)

    def test_valid_punctuated_and_unicode_names_accepted(self):
        form = SignUpForm(
            data=signup_data(first_name="Dr. Mary-Jane", last_name="O'Brien-Ndlovu")
        )
        self.assertTrue(form.is_valid(), form.errors)
        user = form.save()
        self.assertEqual(user.first_name, 'Dr. Mary-Jane')
        self.assertEqual(user.last_name, "O'Brien-Ndlovu")


class EmailAuthenticationFormTests(TestCase):
    def setUp(self):
        self.user = make_user('tariro@example.com', organiser=False)
        self.request = RequestFactory().post('/accounts/login/')

    def test_login_with_mixed_case_email(self):
        form = EmailAuthenticationForm(
            self.request, data={'username': 'Tariro@Example.com', 'password': PASSWORD}
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.get_user(), self.user)

    def test_wrong_password_rejected(self):
        form = EmailAuthenticationForm(
            self.request, data={'username': 'tariro@example.com', 'password': 'nope'}
        )
        self.assertFalse(form.is_valid())
        self.assertIn('Enter a correct email and password.', form.non_field_errors())

    def test_username_field_is_labelled_email(self):
        form = EmailAuthenticationForm(self.request)
        self.assertEqual(form.fields['username'].label, 'Email')

    def test_malformed_email_rejected_with_field_error(self):
        form = EmailAuthenticationForm(
            self.request, data={'username': 'not-an-email', 'password': PASSWORD}
        )
        self.assertFalse(form.is_valid())
        self.assertIn('username', form.errors)
        self.assertIn('Enter a valid email address.', form.errors['username'])

