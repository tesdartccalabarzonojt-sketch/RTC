"""Shared workspace access summary.

Both workspace pages present the same read-only access notice, so the copy
lives here instead of being duplicated per page config (DRY).
"""

WORKSPACE_ACCESS = {
    'eyebrow': 'Workspace access',
    'title': 'Read-only preview',
    'summary': 'Sign in with an authorized account to view or edit datasets.',
    'chips': [
        {'icon': 'fa-lock', 'text': 'Restricted datasets'},
        {'icon': 'fa-user-shield', 'text': 'Role-based access'},
    ],
}
