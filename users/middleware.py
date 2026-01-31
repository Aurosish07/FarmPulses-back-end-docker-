from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin


class ActiveUserMiddleware(MiddlewareMixin):
    """
    Middleware to check if authenticated users are active.
    Blocks deactivated users from accessing any API endpoints except login.
    """

    # Exempt paths that don't require active user check
    EXEMPT_PATHS = [
        '/users/login/',
        '/admin/',
        '/static/',
        '/media/',
    ]

    def process_request(self, request):
        # Skip check for exempt paths
        for path in self.EXEMPT_PATHS:
            if request.path.startswith(path):
                return None

        # Check if user is authenticated
        if hasattr(request, 'user') and request.user.is_authenticated:
            # Check if user is active
            if not request.user.is_active:
                return JsonResponse(
                    {
                        "error": "Your account has been deactivated. Please contact your administrator for assistance.",
                        "code": "account_deactivated"
                    },
                    status=403
                )

        return None
