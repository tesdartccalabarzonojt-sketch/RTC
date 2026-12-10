"""Programs workspace configuration.

Single source of truth for the Programs dashboard. Intro copy, dataset
panels, and program cards are rendered from this data so new panels can be
added without editing markup (Open/Closed Principle).
"""

from .access import WORKSPACE_ACCESS

REGISTRAR = {
    'eyebrow': 'Programs · Calabarzon',
    'title': 'Programs',
    'lead': (
        'Monitor training implementation, scholarship slots, and program '
        'progress from one workspace. Dataset access is granted per account role.'
    ),
    'access': WORKSPACE_ACCESS,
    'panels': [
        {
            'key': 'monitoring',
            'office': 'monitoring',
            'title': 'Monitoring of Training Implementation',
            'meta': 'Training delivery',
            'icon': 'fa-chart-line',
            'variant': 'feature',
            'public_preview': True,
            'preview_note': (
                'Implementation schedule preview. The Excel workbook and edit '
                'controls need office access.'
            ),
            'detail': (
                'The implementation schedule is available for preview. The '
                'underlying Excel workbook and editing require office access — '
                'please contact your system administrator.'
            ),
        },
        {
            'key': 'slots',
            'office': 'scholarship',
            'title': 'No. of Slots in Approved Scholarship Programs',
            'meta': 'Scholarship slots',
            'icon': 'fa-ticket',
            'variant': 'metric',
            'stat_label': 'Total slots',
            'stat_value': '—',
            'stat_key': 'slots',
            'public_preview': True,
            'preview_note': (
                'Scholarship slot preview. The Excel workbook and edit controls '
                'need office access.'
            ),
            'detail': (
                'The scholarship slot list is available for preview. The '
                'underlying Excel workbook and editing require office access — '
                'please contact your system administrator.'
            ),
        },
    ],
    'program_group': {
        'office': 'programs',
        'key': 'status',
        'meta': 'Program reports',
        'title': 'Program status',
        'icon': 'fa-layer-group',
        'detail': (
            'Program status data requires elevated dataset access. Please '
            'contact your system administrator.'
        ),
    },
    'programs': [
        {
            'key': 'approved',
            'title': 'Approved Programs',
            'meta': 'Registration',
            'icon': 'fa-file-circle-check',
        },
        {
            'key': 'implemented',
            'title': 'Implemented Programs',
            'meta': 'Delivery',
            'icon': 'fa-diagram-project',
        },
        {
            'key': 'ongoing',
            'title': 'On-Going Programs',
            'meta': 'Live',
            'icon': 'fa-person-running',
        },
    ],
}
