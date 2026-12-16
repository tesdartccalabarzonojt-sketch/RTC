"""RTC-MEET meeting and action register.

Meetings and their action items live in the database so every signed-in staff
member sees the same institutional register. Staff accounts register meetings
and update action items; only administrators may approve meetings. Anonymous
visitors get a read-only preview of the same records.
"""

from datetime import date

from django.urls import reverse
from django.utils import timezone

from . import permissions
from .models import ActionItem, Meeting

MEETING_TYPES = [
    'Management Committee Meeting',
    'Executive / Administrative Meeting',
    'Technical Working Group Meeting',
    'Section Meeting',
    'Unit Meeting',
    'Committee Meeting',
    'Staff Meeting / General Assembly',
    'Planning and Programming Meeting',
    'Budget and Financial Management Meeting',
    'Quality Management System Meeting',
    'APACC / Accreditation Meeting',
    'Training and Curriculum Development Meeting',
    'Industry Consultation / Partnership Meeting',
    'Stakeholder Consultation Meeting',
    'Project Monitoring and Evaluation Meeting',
    'Special / Ad Hoc Meeting',
    'Other',
]

ACTION_STATUSES = [
    'Not Started',
    'Ongoing',
    'Completed',
    'Delayed',
    'On Hold',
]

APPROVAL_STATUSES = ['For Approval', 'Approved']

ACCESS_SUMMARY = {
    'eyebrow': 'RTC-MEET access',
    'title': 'Preview mode',
    'summary': (
        'The meeting and action registers are read-only until you sign in. '
        'Staff accounts register meetings and update action items; '
        'administrators approve meetings.'
    ),
    'chips': [
        {'icon': 'fa-eye', 'text': 'Read-only records'},
        {'icon': 'fa-pen-to-square', 'text': 'Staff registers'},
        {'icon': 'fa-user-shield', 'text': 'Admin approves'},
    ],
}


def _display_name(user):
    if not user:
        return ''
    return user.get_full_name() or user.username


def _iso(value):
    return value.isoformat() if value else ''


def serialize_meeting(meeting):
    """Return the client payload for one meeting."""
    return {
        'id': meeting.reference,
        'title': meeting.title,
        'type': meeting.type,
        'date': _iso(meeting.date),
        'start': meeting.start,
        'end': meeting.end,
        'venue': meeting.venue,
        'chair': meeting.chair,
        'secretariat': meeting.secretariat,
        'unit': meeting.unit,
        'purpose': meeting.purpose,
        'status': meeting.status,
        'approval': meeting.approval,
        'minutes': meeting.minutes,
        'attendees': meeting.attendees,
        'agenda': meeting.agenda or [],
        'agreements': meeting.agreements or [],
        'created_by': _display_name(meeting.created_by),
        'approved_by': _display_name(meeting.approved_by),
        'approved_at': _iso(meeting.approved_at),
    }


def serialize_action(action):
    """Return the client payload for one action item."""
    return {
        'id': action.reference,
        'meeting': action.meeting.reference,
        'task': action.task,
        'output': action.output,
        'owner': action.owner,
        'unit': action.unit,
        'due': _iso(action.due),
        'status': action.status,
        'progress': action.progress,
        'priority': action.priority,
        'evidence': action.evidence,
        'update': action.latest_update,
        'updated': _iso(action.updated_at.date()) if action.updated_at else '',
        'updated_by': _display_name(action.updated_by),
    }


def serialize_state():
    """Return the full register shared by the page and the JSON endpoint."""
    meetings = Meeting.objects.select_related('created_by', 'approved_by')
    actions = ActionItem.objects.select_related('meeting', 'updated_by')
    return {
        'meetings': [serialize_meeting(meeting) for meeting in meetings],
        'actions': [serialize_action(action) for action in actions],
    }


def build_config(request):
    """Return the role-aware page configuration for the browser."""
    user = request.user
    login_path = reverse('login')
    is_admin = permissions.is_admin(user)
    can_register = permissions.can_register_meetings(user)
    return {
        'authenticated': bool(getattr(user, 'is_authenticated', False)),
        'role': permissions.role_label(user),
        'can_register': can_register,
        'can_approve': is_admin,
        'can_delete': can_register or is_admin,
        'login_url': f'{login_path}?next={request.path}',
        'api_url': reverse('rtc_meet_api'),
        'meeting_types': MEETING_TYPES,
        'action_statuses': ACTION_STATUSES,
        'approval_statuses': APPROVAL_STATUSES,
        'today': date.today().isoformat(),
    }


def _text(payload, key, *, required=False, max_length=None):
    value = str(payload.get(key, '') or '').strip()
    if required and not value:
        raise ValueError(f'{key.replace("_", " ").capitalize()} is required.')
    if max_length:
        value = value[:max_length]
    return value


def _parse_date(value, label):
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        raise ValueError(f'{label} must be a valid date.') from None


def _next_reference(model, prefix, year):
    scope = f'{prefix}-{year}-'
    highest = 0
    for reference in model.objects.filter(
        reference__startswith=scope,
    ).values_list('reference', flat=True):
        sequence = reference[len(scope):]
        if sequence.isdigit():
            highest = max(highest, int(sequence))
    return f'{scope}{highest + 1:03d}'


def _clean_items(value, fields):
    if not isinstance(value, list):
        return []
    cleaned = []
    for item in value[:50]:
        if isinstance(item, str):
            text = item.strip()
            if text:
                cleaned.append({fields[0]: text[:500]})
            continue
        if not isinstance(item, dict):
            continue
        row = {}
        for name, limit in fields:
            text = str(item.get(name, '') or '').strip()
            if text:
                row[name] = text[:limit]
        if row:
            # ensure a title-like field exists when possible
            if fields and fields[0][0] not in row:
                # pick first non-empty
                first = next(iter(row.values()), '')
                if first:
                    row[fields[0][0]] = first
            cleaned.append(row)
    return cleaned


def _meeting_fields(payload):
    title = _text(payload, 'title', required=True, max_length=200)
    meeting_type = _text(payload, 'type', required=True, max_length=120)
    unit = _text(payload, 'unit', required=True, max_length=160)
    meeting_date = _parse_date(payload.get('date'), 'Meeting date')
    raw_attendees = payload.get('attendees', None)
    try:
        attendees = int(raw_attendees)
    except (TypeError, ValueError):
        raise ValueError('Number of attendees is required.') from None
    if attendees < 0:
        raise ValueError('Number of attendees must be 0 or greater.')

    fields = {
        'title': title,
        'type': meeting_type,
        'date': meeting_date,
        'start': _text(payload, 'start', required=True, max_length=5),
        'end': _text(payload, 'end', required=True, max_length=5),
        'venue': _text(payload, 'venue', required=True, max_length=200),
        'chair': _text(payload, 'chair', required=True, max_length=120),
        'secretariat': _text(payload, 'secretariat', required=True, max_length=120),
        'unit': unit,
        'purpose': _text(payload, 'purpose', required=True),
        'minutes': _text(payload, 'minutes', required=True),
        'attendees': attendees,
    }
    if 'agenda' in payload:
        fields['agenda'] = _clean_items(payload.get('agenda') or [], [('title', 500), ('owner', 160), ('time', 40)])
        if not fields['agenda']:
            raise ValueError('At least one agenda/discussion item is required.')
    if 'agreements' in payload:
        fields['agreements'] = _clean_items(payload.get('agreements') or [], [('title', 500), ('decision', 500), ('owner', 160), ('due', 20), ('status', 60)])
        if not fields['agreements']:
            raise ValueError('At least one agreement/decision is required.')
    return fields


def create_meeting(user, payload):
    """Register a meeting; it always starts awaiting administrator approval."""
    fields = _meeting_fields(payload)
    reference = _next_reference(Meeting, 'RTC-MEET', fields['date'].year)
    Meeting.objects.create(
        reference=reference,
        status='Conducted',
        approval='For Approval',
        created_by=user,
        **fields,
    )
    return reference


def update_meeting(user, reference, payload):
    """Update a registered meeting's details; staff only (enforced by the view)."""
    meeting = Meeting.objects.filter(reference=str(reference or '')).first()
    if meeting is None:
        raise ValueError('Meeting not found.')
    fields = _meeting_fields(payload)
    for key, value in fields.items():
        setattr(meeting, key, value)
    meeting.save()
    return meeting.reference


def delete_meeting(user, reference):
    """Delete a registered meeting; staff only (enforced by the view)."""
    meeting = Meeting.objects.filter(reference=str(reference or '')).first()
    if meeting is None:
        raise ValueError('Meeting not found.')
    meeting_ref = meeting.reference
    meeting.delete()  # cascades to action items
    return meeting_ref


def approve_meeting(user, reference):
    """Mark a meeting approved; administrators only (enforced by the view)."""
    meeting = Meeting.objects.filter(reference=str(reference or '')).first()
    if meeting is None:
        raise ValueError('Meeting not found.')

    if meeting.approval != 'Approved':
        meeting.approval = 'Approved'
        meeting.approved_by = user
        meeting.approved_at = timezone.now()
        meeting.save(update_fields=['approval', 'approved_by', 'approved_at', 'updated_at'])

    return meeting.reference


def unapprove_meeting(user, reference):
    """Return a meeting to For Approval; administrators only (enforced by the view)."""
    meeting = Meeting.objects.filter(reference=str(reference or '')).first()
    if meeting is None:
        raise ValueError('Meeting not found.')

    if meeting.approval != 'For Approval':
        meeting.approval = 'For Approval'
        meeting.approved_by = None
        meeting.approved_at = None
        meeting.save(update_fields=['approval', 'approved_by', 'approved_at', 'updated_at'])

    return meeting.reference


def create_action(user, payload):
    """Add a commitment to a meeting's action register."""
    meeting = Meeting.objects.filter(
        reference=str(payload.get('meeting', '') or ''),
    ).first()
    if meeting is None:
        raise ValueError('Choose the meeting that raised this action item.')

    task = _text(payload, 'task', required=True)
    owner = _text(payload, 'owner', required=True, max_length=160)
    due = _parse_date(payload.get('due'), 'Target completion date')
    reference = _next_reference(ActionItem, 'ACT', due.year)

    ActionItem.objects.create(
        reference=reference,
        meeting=meeting,
        task=task,
        output=_text(payload, 'output', max_length=255),
        owner=owner,
        unit=_text(payload, 'unit', max_length=160),
        due=due,
        status='Not Started',
        progress=0,
        priority=_text(payload, 'priority', max_length=20) or 'Medium',
        updated_by=user,
    )
    return reference


def update_action(user, reference, payload):
    """Record a progress update on one action item."""
    action = ActionItem.objects.filter(
        reference=str(reference or ''),
    ).first()
    if action is None:
        raise ValueError('Action item not found.')

    try:
        progress = max(0, min(100, int(payload.get('progress', action.progress) or 0)))
    except (TypeError, ValueError):
        raise ValueError('Progress must be a number between 0 and 100.') from None

    status = str(payload.get('status', action.status) or action.status).strip()
    if status not in ACTION_STATUSES:
        raise ValueError('Choose a valid action status.')

    # A reported 100% still needs evaluator verification before formal closure.
    if progress == 100 and status == 'Completed':
        status = 'Ongoing'

    action.progress = progress
    action.status = status
    action.latest_update = _text(payload, 'update', max_length=None)
    action.evidence = _text(payload, 'evidence')
    action.updated_by = user
    action.save(
        update_fields=[
            'progress',
            'status',
            'latest_update',
            'evidence',
            'updated_by',
            'updated_at',
        ],
    )
    return action.reference


def delete_action(user, reference):
    """Delete an action item; staff or administrator (enforced by the view)."""
    action = ActionItem.objects.filter(reference=str(reference or '')).first()
    if action is None:
        raise ValueError('Action item not found.')
    action_ref = action.reference
    action.delete()
    return action_ref
