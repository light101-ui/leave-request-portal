from .views import is_manager


def manager_flag(request):
    """Expose ``is_manager`` to every template for nav rendering."""
    return {'is_manager': is_manager(request.user)}
