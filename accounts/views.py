"""Module: views."""
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render
from django.contrib.auth import get_user_model

from system_admin.services import mark_login_failure, clear_login_failures

class GIFMISLoginView(LoginView):
    template_name = "accounts/login.html"

    def form_valid(self, form):
        clear_login_failures(form.get_user())
        return super().form_valid(form)

    def form_invalid(self, form):
        username = self.request.POST.get("username", "").strip()
        if username:
            User = get_user_model()
            user = User.objects.filter(username__iexact=username).first()
            if user:
                mark_login_failure(user)
        return super().form_invalid(form)

def logout_view(request):
    logout(request)
    return redirect("accounts:login")

@login_required
def profile(request): return render(request,'accounts/profile.html')
