"""Template context shared by every page's top bar."""

from . import permissions


def account(request):
    """Expose the signed-in account, its role, and editable offices."""
    user = getattr(request, 'user', None)

    if user is None or not user.is_authenticated:
        return {
            'account': {
                'authenticated': False,
                'name': '',
                'initials': '',
                'role': '',
                'is_admin': False,
                'can_manage_staff': False,
                'offices': [],
                'editable_offices': [],
            }
        }

    name = user.get_full_name() or user.username
    parts = [part for part in name.split() if part]
    initials = ''.join(part[0].upper() for part in parts[:2]) or user.username[:2].upper()
    offices = permissions.editable_offices(user)

    return {
        'account': {
            'authenticated': True,
            'name': name,
            'initials': initials,
            'role': permissions.role_label(user),
            'is_admin': permissions.is_admin(user),
            'can_manage_staff': permissions.can_manage_staff(user),
            'offices': [office['short'] for office in offices],
            'editable_offices': [office['key'] for office in offices],
        }
    }
