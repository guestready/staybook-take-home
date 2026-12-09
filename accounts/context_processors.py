from accounts.models import Membership


def current_client(request):
    if not request.user.is_authenticated:
        return {}
    try:
        return {"current_client": request.user.membership.client}
    except Membership.DoesNotExist:
        return {}
