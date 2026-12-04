from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from .forms import EmailAuthenticationForm, SignUpForm
from .redirects import role_redirect_url


def _safe_next_url(request):
    next_url = request.POST.get('next') or request.GET.get('next') or ''
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return ''


def signup(request):
    if request.user.is_authenticated:
        return redirect(role_redirect_url(request.user))

    next_url = _safe_next_url(request)
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, f'Welcome to EventEase, {user.first_name}.')
            return redirect(next_url or role_redirect_url(user))
    else:
        form = SignUpForm()

    login_form = EmailAuthenticationForm(request)
    login_form.fields['username'].widget.attrs.pop('autofocus', None)
    context = {
        'signup_form': form,
        'login_form': login_form,
        'next': next_url,
        'active_form': 'signup',
    }
    return render(request, 'accounts/signup.html', context)


class EmailLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = EmailAuthenticationForm
    redirect_authenticated_user = True

    def get_default_redirect_url(self):
        return role_redirect_url(self.request.user)

    def form_valid(self, form):
        response = super().form_valid(form)
        name = self.request.user.first_name or self.request.user.get_username()
        messages.success(self.request, f'Welcome back, {name}.')
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['login_form'] = context['form']
        context['signup_form'] = SignUpForm()
        context['active_form'] = 'login'
        return context


class EventEaseLogoutView(LogoutView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        messages.info(request, 'You have been logged out.')
        return response
