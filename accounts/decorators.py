from functools import wraps
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import UserPassesTestMixin


def role_required(*allowed_roles):
    """
    Decorator that checks if the user has one of the allowed roles.
    Usage: @role_required('MANAGER', 'CASHIER')
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            raise PermissionDenied("You don't have permission to access this page.")
        return wrapper
    return decorator


def manager_required(view_func):
    """Decorator for manager-only views."""
    return role_required('MANAGER')(view_func)


def cashier_required(view_func):
    """Decorator for cashier-only views."""
    return role_required('CASHIER', 'MANAGER')(view_func)


def waiter_required(view_func):
    """Decorator for waiter-only views."""
    return role_required('WAITER', 'MANAGER')(view_func)


class RoleRequiredMixin(UserPassesTestMixin):
    """
    Mixin for class-based views that require specific roles.
    Set allowed_roles as a class attribute.
    """
    allowed_roles = []
    
    def test_func(self):
        if not self.request.user.is_authenticated:
            return False
        return self.request.user.role in self.allowed_roles


class ManagerRequiredMixin(RoleRequiredMixin):
    """Mixin for manager-only class-based views."""
    allowed_roles = ['MANAGER']


class CashierRequiredMixin(RoleRequiredMixin):
    """Mixin for cashier/manager class-based views."""
    allowed_roles = ['CASHIER', 'MANAGER']


class WaiterRequiredMixin(RoleRequiredMixin):
    """Mixin for waiter/manager class-based views."""
    allowed_roles = ['WAITER', 'MANAGER']
