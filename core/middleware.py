from django.contrib.auth import get_user_model, login


class LocalAutoLoginMiddleware:
    """Used only by the installed desktop app: signs in a built-in local user."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if not request.user.is_authenticated:
            User = get_user_model()
            user = User.objects.filter(username='local').first()
            if user is None:
                user = User(username='local', is_staff=True, is_superuser=True)
                user.set_unusable_password()
                user.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        return self.get_response(request)