"""Dashboard menu configuration.

Single source of truth for the dashboard tiles. Templates and scripts render
from this data, so adding or reordering a module does not require editing
markup (Open/Closed Principle).
"""

MODULES = [
    {
        'slug': 'utpras',
        'label': 'UTPRAS',
        'icon': 'fa-chart-bar',
        'hint': 'TVET program registration',
        'route': 'utpras',
    },
    {
        'slug': 'assessment',
        'label': 'ASSESSMENT',
        'icon': 'fa-project-diagram',
        'hint': 'Competency assessment',
    },
    {
        'slug': 'job-linkages',
        'label': 'JOB LINKAGES',
        'icon': 'fa-handshake',
        'hint': 'Employment connections',
    },
    {
        'slug': 'registrar',
        'label': 'REGISTRAR',
        'icon': 'fa-list-alt',
        'hint': 'Programs and records',
        'route': 'registrar',
    },
    {
        'slug': 'admin',
        'label': 'ADMIN',
        'icon': 'fa-chart-pie',
        'hint': 'System administration',
    },
    {
        'slug': 'compliance-audit',
        'label': 'COMPLIANCE AUDIT',
        'icon': 'fa-clipboard-check',
        'hint': 'Quality assurance',
        'route': 'compliance_audit',
    },
    {
        'slug': 'rtc-meet',
        'label': 'RTC MEET',
        'icon': 'fa-calendar-check',
        'hint': 'Meetings and action items',
        'route': 'rtc_meet',
    },
]
