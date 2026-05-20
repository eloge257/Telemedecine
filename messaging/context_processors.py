from .views import _total_unread


def messaging_unread(request):
    if request.user.is_authenticated and request.user.role in ('doctor', 'patient'):
        return {'messaging_unread_total': _total_unread(request.user)}
    return {'messaging_unread_total': 0}
