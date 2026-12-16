"""UTPRAS workspace configuration.

Single source of truth for the UTPRAS dashboard. Panels follow the scanned
UTPRAS app structure (Registered Programs, MCC/RPL, Registered Diploma) and
use Excel-backed datasets so office accounts can upload/download workbooks.
"""

from .access import WORKSPACE_ACCESS

UTPRAS = {
    'eyebrow': 'UTPRAS A? Calabarzon',
    'title': 'UTPRAS',
    'lead': (
        'Monitor registered programs, micro-credential/RPL recognition, and '
        'diploma records from one workspace. Dataset access is granted per '
        'account role.'
    ),
    'access': WORKSPACE_ACCESS,
    'default_tab': 'registered-programs',
    'tabs': [
        {
            'key': 'registered-programs',
            'label': 'Registered Programs',
            'icon': 'fa-table-list',
            'url_name': 'utpras',
        },
        {
            'key': 'mcc-rpl',
            'label': 'MCC and RPL',
            'icon': 'fa-certificate',
            'url_name': 'utpras_mcc_rpl',
        },
        {
            'key': 'registered-diploma',
            'label': 'Registered Diploma',
            'icon': 'fa-graduation-cap',
            'url_name': 'utpras_registered_diploma',
        },
    ],
    'views': {
        'registered-programs': {
            'section': {
                'eyebrow': 'Registered program monitoring',
                'title': 'RTC ? Calabarzon program registered monitoring report',
                'icon': 'fa-table-list',
                'badge': 'Program registry',
            },
            'dataset': {
                'key': 'registered_programs',
                'public_preview': True,
                'title': 'Registered Programs',
                'description': (
                    'Program registry with sector and status details. Upload a '
                    'workbook with Program Title and Status columns (WTR / NTR).'
                ),
            },
            'sectors': {
                'key': 'industry_sectors',
                'public_preview': True,
                'title': 'Industry Sectors',
                'description': (
                    'Sector totals used for the distribution summary. Upload a '
                    'workbook with Sector and Count columns.'
                ),
            },
            'stats': [
                {'label': 'Total Registered Programs', 'key': 'total', 'value': '?'},
                {'label': 'WTR Programs', 'key': 'wtr', 'value': '?'},
                {'label': 'NTR Programs', 'key': 'ntr', 'value': '?'},
                {'label': 'Industry Sectors', 'key': 'industry-sectors', 'value': '?'},
            ],
        },
        'mcc-rpl': {
            'section': {
                'eyebrow': 'MCC and RPL monitoring',
                'title': 'MCC and RPL programs',
                'icon': 'fa-certificate',
                'badge': 'Recognition records',
            },
            'dataset': {
                'key': 'mcc_rpl',
                'public_preview': True,
                'title': 'MCC dataset',
                'description': 'Micro-credential (MCC) recognition records workbook.',
            },
            'mcc_dataset': {
                'key': 'mcc',
                'public_preview': True,
                'title': 'MCC dataset',
                'description': 'Micro-credential (MCC) recognition records workbook.',
            },
            'rpl_dataset': {
                'key': 'rpl',
                'public_preview': True,
                'title': 'RPL dataset',
                'description': 'Recognition of Prior Learning (RPL) records workbook.',
            },
            'stats': [
                {'label': 'Total MCC/RPL Records', 'key': 'total', 'value': '?'},
                {'label': 'MCC', 'key': 'mcc', 'value': '?'},
                {'label': 'RPL', 'key': 'rpl', 'value': '?'},
            ],
        },
        'registered-diploma': {
            'section': {
                'eyebrow': 'Diploma monitoring',
                'title': 'Registered diploma programs',
                'icon': 'fa-graduation-cap',
                'badge': 'Diploma records',
            },
            'count': {
                'key': 'count',
                'title': 'No. of Registered Diploma Programs',
                'description': 'Upload the total registered diploma count workbook.',
                'unit': 'diploma programs',
            },
            'dataset': {
                'key': 'registered_diploma',
                'public_preview': True,
                'title': 'Registered diploma dataset',
                'description': 'Diploma program records workbook.',
            },
        },
    },
}


def utpras_tab(tab=None):
    """Return a supported UTPRAS tab key."""
    if tab in UTPRAS['views']:
        return tab
    return UTPRAS['default_tab']


def _tab_context(tab):
    return next(item for item in UTPRAS['tabs'] if item['key'] == tab)


def utpras_copy(tab=None):
    """Build template-ready UTPRAS copy for one tab."""
    active = utpras_tab(tab)
    active_tab = _tab_context(active)
    return {
        'eyebrow': UTPRAS['eyebrow'],
        'title': UTPRAS['title'],
        'lead': UTPRAS['lead'],
        'access': UTPRAS['access'],
        'tabs': [dict(item) for item in UTPRAS['tabs']],
        'active_tab': active,
        'active_view': UTPRAS['views'][active],
        'active_url_name': active_tab['url_name'],
    }
