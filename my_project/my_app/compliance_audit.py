"""Compliance Audit workspace configuration.

Single source of truth for the Compliance Audit page. The audit dataset cards
and the distribution panel are rendered from this data, so new panels can be
added without editing markup (Open/Closed Principle).
"""

from .access import WORKSPACE_ACCESS

COMPLIANCE_AUDIT = {
    'eyebrow': 'Quality assurance · Calabarzon',
    'title': 'Compliance Audit',
    'lead': (
        'Review audited qualifications and assessment coverage in UTPRAS. '
        'Dataset access is granted per account role.'
    ),
    'access': WORKSPACE_ACCESS,
    'default_tab': 'utpras',
    'tabs': [
        {
            'key': 'assessment',
            'label': 'Assessment',
            'icon': 'fa-clipboard-check',
            'url_name': 'compliance_audit_assessment',
        },
        {
            'key': 'utpras',
            'label': 'UTPRAS',
            'icon': 'fa-database',
            'url_name': 'compliance_audit',
        },
    ],
    'section': {
        'eyebrow': 'UTPRAS · Assessment',
        'title': 'Audit overview',
        'badge': 'Restricted',
        'icon': 'fa-shield-halved',
    },
    'assessment': {
        'coverage': {
            'title': 'Assessment coverage',
            'meta': 'Summary',
            'icon': 'fa-chart-simple',
            'value': '\u2014',
            'label': 'assessed qualifications',
            'detail': (
                'Assessment summary requires admin access. Please contact '
                'your system administrator for permission.'
            ),
        },
        'count': {
            'title': 'No. of Assessed Qualifications',
            'detail': (
                'Number of Assessed Qualifications data requires admin access. '
                'Please contact your system administrator.'
            ),
        },
        'dataset': {
            'title': 'Assessed Qualifications',
            'public_preview': True,
            'preview_note': (
                'Qualification list preview. Editing the workbook requires office access.'
            ),
            'detail': (
                'Assessed Qualifications dataset requires admin access. '
                'Please contact your system administrator.'
            ),
        },
        'distribution': {
            'title': 'Percentage Distribution of Assessed Qualifications',
            'meta': 'Distribution',
            'icon': 'fa-chart-pie',
            'public_preview': True,
            'preview_note': (
                'Distribution preview. Editing the workbook requires office access.'
            ),
            'detail': (
                'Percentage Distribution of Assessed Qualifications data requires '
                'admin access. Please contact your system administrator.'
            ),
        },
    },
    'coverage': {
        'title': 'Audit coverage',
        'meta': 'Summary',
        'icon': 'fa-chart-simple',
        'value': '—',
        'label': 'audited qualifications',
        'detail': (
            'Compliance Audit summary requires admin access. Please contact '
            'your system administrator for permission.'
        ),
    },
    'count': {
        'title': 'No. of Audited Qualifications',
        'detail': (
            'Number of Audited Qualifications data requires admin access. '
            'Please contact your system administrator.'
        ),
    },
    'dataset': {
        'title': 'Audited Qualifications in UTPRAS',
        'public_preview': True,
        'preview_note': (
            'Qualification list preview. Editing the workbook requires office access.'
        ),
        'detail': (
            'Audited Qualifications in UTPRAS dataset requires admin access. '
            'Please contact your system administrator.'
        ),
    },
    'distribution': {
        'title': 'Percentage Distribution of Audited Qualifications',
        'meta': 'Distribution',
        'icon': 'fa-chart-pie',
        'public_preview': True,
        'preview_note': (
            'Distribution preview. Editing the workbook requires office access.'
        ),
        'detail': (
            'Percentage Distribution of Audited Qualifications data requires '
            'admin access. Please contact your system administrator.'
        ),
    },
}
