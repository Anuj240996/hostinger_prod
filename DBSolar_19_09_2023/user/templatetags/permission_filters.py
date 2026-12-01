"""
Template tags for checking module permissions
"""
from django import template
from user.permissions import (
    has_cp_module_view,
    has_cp_operation,
    has_portal_access,
    has_nav_url_access,
    is_registered_menu_url,
)

register = template.Library()

# Always available in the sidebar for signed-in staff (not CP-gated).
_MENU_ALWAYS_ALLOW = frozenset(
    {
        "user-logout",
        "user-login",
        "user:no_access",
        "no_access",
        "firereport-changePassword",
    }
)


@register.filter(name='has_module_permission')
def has_module_permission(user, module_name):
    """
    Check if user has view permission for a module.
    Usage: {% if user|has_module_permission:"employee" %}
    """
    try:
        return has_cp_module_view(user, module_name)
    except Exception:
        return False


@register.filter(name='has_module_operation')
def has_module_operation(user, permission_string):
    """
    Check if user has a specific operation permission for a module.
    Usage: {% if user|has_module_operation:"employee:add" %}
    Format: "module_name:operation"
    """
    try:
        parts = permission_string.split(':')
        if len(parts) != 2:
            return False
        
        module_name, operation = parts

        return has_cp_operation(user, module_name, operation)
    except Exception:
        return False


@register.filter(name="has_portal_access")
def has_portal_access_filter(user, portal_name: str):
    """
    Check if user has access to a portal/dashboard.
    Usage: {% if user|has_portal_access:"vendor" %}
    """
    try:
        return has_portal_access(user, portal_name)
    except Exception:
        return False


@register.filter(name="is_associate_staff")
def is_associate_staff_filter(user):
    """
    True for staff users with Profile.department == 'Associate'.
    Usage: {% if user|is_associate_staff %}
    """
    try:
        from customer.staff_access import is_associate_staff

        return is_associate_staff(user)
    except Exception:
        return False


@register.filter(name="is_stockist_staff")
def is_stockist_staff_filter(user):
    """
    True for staff users with Profile.department == 'Stockist'.
    Usage: {% if user|is_stockist_staff %}
    """
    try:
        from customer.staff_access import is_stockist_staff

        return is_stockist_staff(user)
    except Exception:
        return False


@register.filter(name="has_url_permission")
def has_url_permission_filter(user, url_name: str):
    """
    Sidebar/menu visibility against Control Panel nav grants.

    For staff: only registered CP menu URLs with an explicit grant show.
    Unregistered url_names must NOT open menus for all staff (deny).
    Middleware still uses has_nav_url_access for non-menu page access.
    """
    try:
        if not user or not getattr(user, "is_authenticated", False):
            return False
        if getattr(user, "is_superuser", False):
            return True
        if url_name in _MENU_ALWAYS_ALLOW:
            return True
        # Consumers are not CP-gated for their portal menus
        if not getattr(user, "is_staff", False):
            return has_nav_url_access(user, url_name)
        # Staff menus: deny anything not in the CP nav registry
        if not is_registered_menu_url(url_name):
            return False
        return has_nav_url_access(user, url_name)
    except Exception:
        return False
