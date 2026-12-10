"""Shared workspace access summary.

Both workspace pages present the same read-only access notice, so the copy
lives here instead of being duplicated per page config (DRY).
"""

WORKSPACE_ACCESS = {
    'eyebrow': 'Workspace access',
    'title': 'Read-only preview',
    'summary': (
        'Dataset permissions are assigned by account role. Contact the RTC '
        'administrator for elevated access.'
    ),
    'chips': [
        {'icon': 'fa-lock', 'text': 'Restricted datasets'},
        {'icon': 'fa-user-shield', 'text': 'Role-based'},
    ],
}
