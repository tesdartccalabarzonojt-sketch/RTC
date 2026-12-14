"""Seed the RTC-MEET demonstration register.

The meeting and action records were previously kept only in each browser's
local storage. They now live in the database so the page can be shared by the
whole RTC, so the original demonstration records move here as the starting
register. Administrators and staff may add real records on top of them.
"""

from datetime import date

from django.db import migrations

MEETINGS = [
    {
        'reference': 'RTC-MEET-2026-001',
        'title': 'Management Committee Meeting – December',
        'type': 'Management Committee Meeting',
        'date': date(2026, 12, 3),
        'start': '09:00',
        'end': '11:30',
        'venue': 'RTC-CALABARZON Conference Room',
        'chair': 'RTC Administrator',
        'secretariat': 'RTC Secretariat',
        'unit': 'Management Committee',
        'purpose': (
            'Review of institutional priorities, operational concerns, and '
            'year-end deliverables.'
        ),
        'status': 'Conducted',
        'approval': 'Approved',
        'minutes': (
            'https://contoso.sharepoint.com/sites/RTC-MEET/Minutes/2026/'
            'RTC-MEET-2026-001.pdf'
        ),
        'attendees': 12,
        'agenda': [
            {
                'title': 'Year-end accomplishment and targets',
                'discussion': 'Units presented status of CY 2026 deliverables.',
            },
            {
                'title': 'Staff development priorities',
                'discussion': (
                    'Consolidate priority learning interventions for the next '
                    'cycle.'
                ),
            },
        ],
        'agreements': [
            {
                'title': 'Submit consolidated year-end accomplishment report',
                'owner': 'Unit Heads',
                'due': '2026-12-12',
                'status': 'Ongoing',
            },
            {
                'title': 'Prepare proposed 2027 staff development calendar',
                'owner': 'Administrative, Financial & Support Section',
                'due': '2026-12-18',
                'status': 'Not Started',
            },
        ],
    },
    {
        'reference': 'RTC-MEET-2026-002',
        'title': 'Quality Management and APACC Follow-through',
        'type': 'Quality Management System Meeting',
        'date': date(2026, 11, 26),
        'start': '13:30',
        'end': '15:00',
        'venue': 'Training Room 2',
        'chair': 'Supervising TESD Specialist',
        'secretariat': 'Quality Secretariat',
        'unit': 'Quality & Records Management Unit',
        'purpose': (
            'Review quality improvement actions and APACC post-validation '
            'commitments.'
        ),
        'status': 'Conducted',
        'approval': 'Approved',
        'minutes': (
            'https://contoso.sharepoint.com/sites/RTC-MEET/Minutes/2026/'
            'RTC-MEET-2026-002.pdf'
        ),
        'attendees': 8,
        'agenda': [
            {
                'title': 'Status of quality improvement actions',
                'discussion': 'Review of open actions and evidence.',
            },
        ],
        'agreements': [
            {
                'title': 'Update the quality improvement action register',
                'owner': 'Quality & Records Management Unit',
                'due': '2026-12-08',
                'status': 'Completed',
            },
        ],
    },
    {
        'reference': 'RTC-MEET-2026-003',
        'title': (
            'Industry Consultation – Diploma in Electro-Mechanical Technology'
        ),
        'type': 'Industry Consultation / Partnership Meeting',
        'date': date(2026, 11, 18),
        'start': '10:00',
        'end': '12:00',
        'venue': 'RTC-CALABARZON Innovation Center',
        'chair': 'RTC Administrator',
        'secretariat': 'Training Secretariat',
        'unit': 'Training & Curriculum Development Unit',
        'purpose': 'Validate proposed qualification design with industry partners.',
        'status': 'Conducted',
        'approval': 'For Approval',
        'minutes': '',
        'attendees': 15,
        'agenda': [
            {
                'title': 'Review of qualification structure',
                'discussion': (
                    'Industry partners provided recommendations on competencies.'
                ),
            },
        ],
        'agreements': [
            {
                'title': 'Integrate industry feedback into qualification draft',
                'owner': 'Training & Curriculum Development Unit',
                'due': '2026-12-15',
                'status': 'Ongoing',
            },
        ],
    },
]

ACTIONS = [
    {
        'reference': 'ACT-2026-001',
        'meeting': 'RTC-MEET-2026-001',
        'task': 'Submit consolidated year-end accomplishment report',
        'output': 'Consolidated and validated report',
        'owner': 'Unit Heads',
        'unit': 'All Units',
        'due': date(2026, 12, 12),
        'status': 'Ongoing',
        'progress': 65,
        'priority': 'High',
        'evidence': '',
        'latest_update': 'Initial unit submissions received.',
    },
    {
        'reference': 'ACT-2026-002',
        'meeting': 'RTC-MEET-2026-001',
        'task': 'Prepare proposed 2027 staff development calendar',
        'output': 'Draft annual staff development calendar',
        'owner': 'Administrative, Financial & Support Section',
        'unit': 'Administrative, Financial & Support Section',
        'due': date(2026, 12, 18),
        'status': 'Not Started',
        'progress': 0,
        'priority': 'Medium',
        'evidence': '',
        'latest_update': 'Awaiting consolidation of unit training needs.',
    },
    {
        'reference': 'ACT-2026-003',
        'meeting': 'RTC-MEET-2026-002',
        'task': 'Update the quality improvement action register',
        'output': 'Updated action register with evidence links',
        'owner': 'Quality & Records Management Unit',
        'unit': 'Quality & Records Management Unit',
        'due': date(2026, 12, 8),
        'status': 'Completed',
        'progress': 100,
        'priority': 'Medium',
        'evidence': (
            'https://contoso.sharepoint.com/sites/RTC-MEET/Evidence/'
            'quality-register.xlsx'
        ),
        'latest_update': 'Register updated and reviewed.',
    },
    {
        'reference': 'ACT-2026-004',
        'meeting': 'RTC-MEET-2026-003',
        'task': 'Integrate industry feedback into qualification draft',
        'output': 'Revised Diploma qualification draft',
        'owner': 'Training & Curriculum Development Unit',
        'unit': 'Technical & Training Section',
        'due': date(2026, 12, 15),
        'status': 'Ongoing',
        'progress': 40,
        'priority': 'High',
        'evidence': '',
        'latest_update': 'Feedback matrix is being consolidated.',
    },
    {
        'reference': 'ACT-2026-005',
        'meeting': 'RTC-MEET-2026-001',
        'task': 'Finalize inventory of pending procurement requirements',
        'output': 'Consolidated procurement requirements',
        'owner': 'Administrative, Financial & Support Section',
        'unit': 'Administrative, Financial & Support Section',
        'due': date(2026, 12, 2),
        'status': 'Delayed',
        'progress': 70,
        'priority': 'High',
        'evidence': '',
        'latest_update': (
            'Awaiting two unit submissions; revised completion date to be '
            'proposed.'
        ),
    },
]


def seed_register(apps, schema_editor):
    Meeting = apps.get_model('my_app', 'Meeting')
    ActionItem = apps.get_model('my_app', 'ActionItem')

    if Meeting.objects.exists():
        return

    meetings = {}
    for row in MEETINGS:
        meeting = Meeting.objects.create(**row)
        meetings[meeting.reference] = meeting

    for row in ACTIONS:
        values = dict(row)
        meeting = meetings[values.pop('meeting')]
        ActionItem.objects.create(meeting=meeting, **values)


def unseed_register(apps, schema_editor):
    Meeting = apps.get_model('my_app', 'Meeting')
    ActionItem = apps.get_model('my_app', 'ActionItem')

    ActionItem.objects.filter(
        reference__in=[row['reference'] for row in ACTIONS],
    ).delete()
    Meeting.objects.filter(
        reference__in=[row['reference'] for row in MEETINGS],
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('my_app', '0005_meeting_actionitem'),
    ]

    operations = [
        migrations.RunPython(seed_register, unseed_register),
    ]
