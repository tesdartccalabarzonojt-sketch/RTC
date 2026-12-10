"""Special Clients workspace configuration.

Single source of truth for the Special Clients page. Client groups and the
restricted dataset cards are rendered from this data, so new groups can be
added without touching markup (Open/Closed Principle).
"""

from .access import WORKSPACE_ACCESS

SPECIAL_CLIENTS = {
    'eyebrow': 'Learner records · Calabarzon',
    'title': 'Special Clients',
    'lead': (
        'Review the special client groups served by the center and track their '
        'enrolment and completion. Dataset access is granted per account role.'
    ),
    'access': WORKSPACE_ACCESS,
    'office': 'special-clients',
    'clients': [
        {
            'key': '4ps',
            'label': '4Ps Beneficiaries',
            'icon': 'fa-people-group',
            'detail': (
                '4Ps Beneficiaries data requires admin access. Please contact '
                'your system administrator for permission.'
            ),
        },
        {
            'key': 'pwd',
            'label': 'PWD Beneficiaries',
            'icon': 'fa-wheelchair',
            'detail': (
                'PWD Beneficiaries data requires admin access. Please contact '
                'your system administrator for permission.'
            ),
        },
        {
            'key': 'carp',
            'label': 'CARP Beneficiaries',
            'icon': 'fa-seedling',
            'detail': (
                'CARP Beneficiaries data requires admin access. Please contact '
                'your system administrator for permission.'
            ),
        },
        {
            'key': 'probationers',
            'label': 'Probationers Parolees and Pardonees',
            'icon': 'fa-scale-balanced',
            'detail': (
                'Probationers, Parolees and Pardonees data requires admin access. '
                'Please contact your system administrator.'
            ),
        },
        {
            'key': 'drug',
            'label': 'Drug Dependents',
            'icon': 'fa-hand-holding-medical',
            'detail': (
                'Drug Dependents data requires admin access. Please contact your '
                'system administrator for permission.'
            ),
        },
        {
            'key': 'repat',
            'label': 'Repat Beneficiaries',
            'icon': 'fa-plane-arrival',
            'detail': (
                'Repat Beneficiaries data requires admin access. Please contact '
                'your system administrator for permission.'
            ),
        },
        {
            'key': 'eo70',
            'label': 'EO 70 and Former Rebels',
            'icon': 'fa-dove',
            'detail': (
                'EO 70 and Former Rebels data requires admin access. Please '
                'contact your system administrator.'
            ),
        },
        {
            'key': 'senior',
            'label': 'Senior Citizen Beneficiaries',
            'icon': 'fa-person-cane',
            'detail': (
                'Senior Citizen Beneficiaries data requires admin access. Please '
                'contact your system administrator.'
            ),
        },
        {
            'key': 'eo90',
            'label': 'EO 90 Beneficiaries',
            'icon': 'fa-clipboard-check',
            'detail': (
                'EO 90 Beneficiaries data requires admin access. Please contact '
                'your system administrator for permission.'
            ),
        },
        {
            'key': 'solo',
            'label': 'Solo Parent Beneficiaries',
            'icon': 'fa-user-group',
            'detail': (
                'Solo Parent Beneficiaries data requires admin access. Please '
                'contact your system administrator.'
            ),
        },
        {
            'key': 'farmers',
            'label': 'Farmers and Fishermen',
            'icon': 'fa-fish-fins',
            'detail': (
                'Farmers and Fishermen data requires admin access. Please contact '
                'your system administrator.'
            ),
        },
        {
            'key': 'tupad',
            'label': 'TUPAD Beneficiaries',
            'icon': 'fa-broom',
            'detail': (
                'TUPAD Beneficiaries data requires admin access. Please contact '
                'your system administrator for permission.'
            ),
        },
        {
            'key': 'indigenous',
            'label': 'Indigenous People',
            'icon': 'fa-mountain-sun',
            'detail': (
                'Indigenous People data requires admin access. Please contact '
                'your system administrator for permission.'
            ),
        },
        {
            'key': 'uniformed',
            'label': 'Uniformed Beneficiaries',
            'icon': 'fa-shield-halved',
            'detail': (
                'Uniformed Beneficiaries data requires admin access. Please '
                'contact your system administrator.'
            ),
        },
    ],
    'datasets': {
        'title': 'Total No. of Special Client Beneficiaries',
        'meta': 'Aggregated records',
        'icon': 'fa-users-viewfinder',
        'detail': (
            'The total number of special client beneficiaries requires admin '
            'access. Please contact your system administrator.'
        ),
    },
    'totals': {
        'key': 'totals',
        'title': 'Special Client Totals',
        'meta': 'Enrolment and completion',
        'icon': 'fa-chart-pie',
        'detail': (
            'Special client totals require admin access. Please contact your '
            'system administrator.'
        ),
        'fields': [
            {
                'key': 'enrolled',
                'label': 'Total No. of Enrolled',
                'meta': 'Enrolment',
                'icon': 'fa-user-plus',
            },
            {
                'key': 'graduates',
                'label': 'Total No. of Graduates',
                'meta': 'Completion',
                'icon': 'fa-user-graduate',
            },
        ],
    },
}
