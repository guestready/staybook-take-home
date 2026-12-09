from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied

from accounts.models import Client, Membership


def client_of(user) -> Client:
    try:
        return user.membership.client
    except Membership.DoesNotExist:
        raise PermissionDenied("This user does not belong to any client.")


class ClientScopedMixin(LoginRequiredMixin):
    """Sets `self.client` on the view. Every queryset the view shows must be filtered by it."""

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            self.client = client_of(request.user)
        return super().dispatch(request, *args, **kwargs)
