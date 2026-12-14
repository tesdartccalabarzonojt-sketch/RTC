"""Role and office permission helpers.

Two roles exist: administrators (``is_superuser``) and staff. Administrators
may edit every office and manage staff accounts. Staff may edit only the
offices assigned to their :class:`~my_app.models.StaffProfile`.
"""

from .models import StaffProfile
from .offices import OFFICE_KEYS


def is_admin(user):
    """Return ``True`` when the account is an RTC administrator."""
    return bool(getattr(user, 'is_authenticated', False) and user.is_superuser)


def is_staff(user):
    """Return ``True`` when the account is a staff account."""
    return bool(
        getattr(user, 'is_authenticated', False)
        and not user.is_superuser
        and StaffProfile.objects.filter(user=user).exists()
    )


def role_label(user):
    """Human-readable role for the account menu."""
    if is_admin(user):
        return 'Administrator'
    if is_staff(user):
        return 'Staff'
    return ''


def staff_office_keys(user):
    """Return the office keys the account may edit as a ``frozenset``."""
    if not getattr(user, 'is_authenticated', False):
        return frozenset()
    if user.is_superuser:
        return frozenset(OFFICE_KEYS)

    keys = StaffProfile.objects.filter(user=user).values_list(
        'offices__key',
        flat=True,
    )
    return frozenset(key for key in keys if key)


def editable_offices(user):
    """Return the office configs the account may edit."""
    from .offices import OFFICE_INDEX

    return [OFFICE_INDEX[key] for key in OFFICE_INDEX if key in staff_office_keys(user)]


def can_edit_office(user, office_key):
    """Return ``True`` when the account may edit the given office."""
    return office_key in staff_office_keys(user)


def can_manage_staff(user):
    """Only administrators may create or list staff accounts."""
    return is_admin(user)


def can_register_meetings(user):
    """Administrators and staff accounts may record RTC-MEET entries."""
    return is_admin(user) or is_staff(user)

