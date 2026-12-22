import json

from copy import deepcopy

from io import BytesIO

from pathlib import Path

from urllib.parse import urlencode



from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import SetPasswordForm

from django.core.exceptions import PermissionDenied

from django.core.files.base import ContentFile

from django.http import FileResponse, Http404, JsonResponse

from django.shortcuts import get_object_or_404, redirect, render

from django.urls import reverse

from django.utils import timezone

from django.utils.http import url_has_allowed_host_and_scheme

from django.views.decorators.cache import never_cache

from django.views.decorators.http import require_POST



from . import autosync, excel, permissions, sheets

from . import rtc_meet as rtc_meet_domain

from .compliance_audit import COMPLIANCE_AUDIT

from .entries import entry_map, note_for, value_for

from .forms import (

    ComplianceAuditWorkbookForm,

    DatasetSheetForm,

    DatasetWorkbookForm,

    MultiDatasetWorkbookForm,

    StaffCreateForm,

)

from .models import DatasetEntry, Office, StaffProfile

from .navigation import MODULES

from .offices import get_dataset

from .registrar import REGISTRAR

from .special_clients import SPECIAL_CLIENTS

from .utpras import UTPRAS





def _edit_url(request, office_key, dataset_key):

    """Return the editor URL for a dataset, returning to the current page."""

    path = reverse('dataset_edit', args=[office_key, dataset_key])

    return f'{path}?{urlencode({"next": request.path})}'





def _row_cells(row, columns):

    """Return display cells for one tabular dataset row."""

    return [

        {

            'key': column['key'],

            'value': row.get(column['key'], '') or '\u2014',

            'status': column['key'] == 'status',

        }

        for column in columns

    ]





def _annotate(card, entries, office_keys, request, office_key, dataset_key, value_field):

    """Attach permission, preview, editor link, note, and saved data to a card."""

    card['can_edit'] = office_key in office_keys

    card['can_preview'] = bool(card.get('public_preview')) and not card['can_edit']

    card['edit_url'] = _edit_url(request, office_key, dataset_key)

    entry = entries.get((office_key, dataset_key))

    card['note'] = note_for(entries, office_key, dataset_key)

    card['rows'] = entry.rows if entry else []

    if value_field:

        card[value_field] = value_for(entries, office_key, dataset_key)





def _sheet_watch():

    """Return the config that lets a workspace refresh itself."""

    return {

        'url': reverse('sheet_status'),

        'version': autosync.revision(),

        'interval': autosync.POLL_INTERVAL_MS,

    }





@never_cache

def sheet_status(request):

    """Re-import stale Google Sheets and report the saved-data fingerprint.



    Workspace pages poll this endpoint so an open tab reloads itself when a

    linked spreadsheet changes. The actual download is throttled by

    :mod:`my_app.autosync`, so polling never hammers Google.

    """

    autosync.refresh_linked_sheets()

    return JsonResponse(

        {

            'version': autosync.revision(),

            'synced_at': timezone.now().isoformat(),

        }

    )





@never_cache

def home(request):

    """Render the dashboard; menu entries come from the navigation config."""

    modules = MODULES

    available = [module for module in modules if module.get('route')]

    return render(

        request,

        'pages/dashboard.html',

        {

            'modules': modules,

            'module_count': len(modules),

            'available_count': len(available),

            'coming_soon_count': len(modules) - len(available),

        },

    )





def rtc_meet(request):

    """Render the RTC-MEET workspace; anonymous visitors get a read-only preview."""

    return render(

        request,

        'pages/rtc_meet.html',

        {

            'rtc_meet_data': rtc_meet_domain.serialize_state(),

            'rtc_meet_config': rtc_meet_domain.build_config(request),

            'rtc_meet_access': rtc_meet_domain.ACCESS_SUMMARY,

        },

    )





@require_POST

def rtc_meet_api(request):

    """Apply one RTC-MEET register change and return the refreshed registers.



    Staff may create meetings, create action items, and record action progress.

    Only administrators may approve a meeting. Anonymous and unassigned accounts

    are read-only and receive a JSON 403 instead of a redirect, because the page

    calls this endpoint with ``fetch``.

    """

    if not request.user.is_authenticated:

        return JsonResponse(

            {'ok': False, 'error': 'Sign in to update the RTC-MEET register.'},

            status=403,

        )



    try:

        payload = json.loads(request.body or b'{}')

    except (TypeError, ValueError, UnicodeDecodeError):

        return JsonResponse(

            {'ok': False, 'error': 'Invalid request payload.'},

            status=400,

        )



    if not isinstance(payload, dict):

        return JsonResponse(

            {'ok': False, 'error': 'Invalid request payload.'},

            status=400,

        )



    action = payload.get('action')

    is_staff = permissions.can_register_meetings(request.user)
    is_admin = permissions.is_admin(request.user)

    staff_actions = {'meeting-create', 'meeting-update', 'action-create', 'action-update'}
    admin_actions = {'meeting-approve', 'meeting-unapprove'}
    staff_or_admin_actions = {'meeting-delete', 'action-delete'}

    if action in staff_actions and not is_staff:
        return JsonResponse(
            {'ok': False, 'error': 'Only staff accounts can register, edit meetings, or update action items.'},
            status=403,
        )
    if action in admin_actions and not is_admin:
        return JsonResponse(
            {'ok': False, 'error': 'Only administrators can approve or undo meeting approval.'},
            status=403,
        )
    if action in staff_or_admin_actions and not (is_staff or is_admin):
        return JsonResponse(
            {'ok': False, 'error': 'Only staff or administrator accounts can remove meetings or action items.'},
            status=403,
        )
    if action not in staff_actions | admin_actions | staff_or_admin_actions:
        return JsonResponse(
            {'ok': False, 'error': 'Unknown register action.'},
            status=400,
        )

    try:

        if action == 'meeting-create':

            reference = rtc_meet_domain.create_meeting(request.user, payload)

        elif action == 'meeting-update':

            reference = rtc_meet_domain.update_meeting(request.user, payload.get('reference'), payload)

        elif action == 'meeting-delete':

            reference = rtc_meet_domain.delete_meeting(request.user, payload.get('reference'))

        elif action == 'meeting-approve':

            reference = rtc_meet_domain.approve_meeting(request.user, payload.get('reference'))

        elif action == 'meeting-unapprove':

            reference = rtc_meet_domain.unapprove_meeting(request.user, payload.get('reference'))

        elif action == 'action-create':

            reference = rtc_meet_domain.create_action(request.user, payload)

        elif action == 'action-update':

            reference = rtc_meet_domain.update_action(
                request.user,
                payload.get('reference'),
                payload,
            )

        elif action == 'action-delete':

            reference = rtc_meet_domain.delete_action(request.user, payload.get('reference'))

    except ValueError as error:

        return JsonResponse({'ok': False, 'error': str(error)}, status=400)



    state = rtc_meet_domain.serialize_state()

    return JsonResponse({'ok': True, 'created': reference, **state})





@never_cache

def registrar(request):

    """Render the Programs workspace from the registrar config."""

    autosync.refresh_linked_sheets(ttl=autosync.PAGE_SYNC_TTL)

    data = deepcopy(REGISTRAR)

    entries = entry_map()

    editable = permissions.staff_office_keys(request.user)



    def _number(text):

        try:

            return float(str(text).replace(',', '').strip())

        except (TypeError, ValueError):

            return None



    for panel in data['panels']:

        dataset = get_dataset(panel['office'], panel['key'])

        panel['columns'] = dataset.get('columns', []) if dataset else []

        _annotate(

            panel,

            entries,

            editable,

            request,

            panel['office'],

            panel['key'],

            'stat_value',

        )

        can_show_rows = panel['can_edit'] or panel.get('public_preview')

        source_rows = panel['rows'] if can_show_rows else []

        panel['preview_rows'] = source_rows[:5]

        panel['table_rows'] = [_row_cells(row, panel['columns']) for row in source_rows]

        panel['table_preview_rows'] = panel['table_rows'][:5]

        panel['total_rows'] = len(source_rows)

        if panel.get('stat_key'):

            total = 0

            has_value = False

            for row in source_rows:

                value = _number(row.get(panel['stat_key']))

                if value is not None:

                    total += value

                    has_value = True

            panel['stat_value'] = (

                str(int(total)) if has_value and float(total).is_integer() else str(total)

            ) if has_value else '\u2014'



   



    group = data['program_group']

    _annotate(

        group,

        entries,

        editable,

        request,

        group['office'],

        group['key'],

        None,

    )

    values = {

        row.get('key'): row.get('value', '')

        for row in group['rows']

        if row.get('key')

    }

    for program in data['programs']:
        program['value'] = values.get(program['key']) or '\u2014'

    registrar_names = {
        'programs': 'Program Status',
        'monitoring': 'Monitoring',
        'scholarship': 'Scholarship',
    }
    editable_registrar = [
        registrar_names[office_key]
        for office_key in ('programs', 'monitoring', 'scholarship')
        if permissions.can_edit_office(request.user, office_key)
    ]
    data['can_edit'] = bool(editable_registrar)
    data['edit_label'] = 'Edit Programs data'
    data['edit_url'] = (
        f"{reverse('registrar_edit')}?{urlencode({'next': request.path})}"
        if editable_registrar
        else ''
    )

    return render(
        request,
        'pages/registrar.html',
        {'registrar': data, 'sheet_watch': _sheet_watch()},
    )





@never_cache

def special_clients(request):

    """Render the Special Clients workspace from the special clients config."""

    autosync.refresh_linked_sheets(ttl=autosync.PAGE_SYNC_TTL)

    data = deepcopy(SPECIAL_CLIENTS)

    entries = entry_map()

    editable = permissions.staff_office_keys(request.user)

    office_key = data['office']



    _annotate(

        data['datasets'],

        entries,

        editable,

        request,

        office_key,

        'datasets',

        'value',

    )



    def _number(text):

        try:

            return float(str(text).replace(',', '').strip())

        except (TypeError, ValueError):

            return None



    def _display(total, has_value):

        if not has_value:

            return '\u2014'

        return str(int(total)) if float(total).is_integer() else str(total)



    client_group = {

        'office': office_key,

        'key': 'client_groups',

        'title': 'Special client groups',

        'detail': (

            'Special client group data requires admin access. Please contact your '

            'system administrator.'

        ),

    }

    _annotate(

        client_group,

        entries,

        editable,

        request,

        office_key,

        'client_groups',

        None,

    )

    data['client_group'] = client_group

    data['client_names'] = [

        row.get('name', '').strip()

        for row in client_group['rows']

        if row.get('name', '').strip()

    ]



    rows = client_group['rows'] if client_group['can_edit'] else []

    enrolled_total = 0

    graduates_total = 0

    has_enrolled = False

    has_graduates = False

    for row in rows:

        enrolled = _number(row.get('enrolled'))

        graduates = _number(row.get('graduates'))

        if enrolled is not None:

            enrolled_total += enrolled

            has_enrolled = True

        if graduates is not None:

            graduates_total += graduates

            has_graduates = True



    totals = data['totals']

    totals['can_edit'] = client_group['can_edit']

    totals['edit_url'] = client_group['edit_url']

    totals['note'] = client_group['note']

    for field in totals['fields']:

        if field['key'] == 'enrolled':

            field['value'] = _display(enrolled_total, has_enrolled)

        elif field['key'] == 'graduates':

            field['value'] = _display(graduates_total, has_graduates)

        else:

            field['value'] = '\u2014'



    if client_group['can_edit'] and (has_enrolled or has_graduates):

        overall = (

            (enrolled_total if has_enrolled else 0)

            + (graduates_total if has_graduates else 0)

        )

        data['datasets']['value'] = _display(

            overall,

            has_enrolled or has_graduates,

        )

        data['datasets']['is_computed'] = True

    else:

        data['datasets']['value'] = '\u2014'

        data['datasets']['is_computed'] = False

    data['datasets']['can_edit'] = False

    data['can_edit'] = client_group['can_edit']
    data['edit_url'] = (
        f"{reverse('special_clients_edit')}?{urlencode({'next': request.path})}"
        if client_group['can_edit']
        else ''
    )
    data['edit_label'] = 'Edit Special Clients data'

    return render(
        request,
        'pages/special_clients.html',
        {'special_clients': data, 'sheet_watch': _sheet_watch()},
    )


def utpras(request, tab=None):

    """Render the UTPRAS workspace."""

    autosync.refresh_linked_sheets(ttl=autosync.PAGE_SYNC_TTL)

    data = deepcopy(UTPRAS)

    active_tab = tab or data['default_tab']

    entries = entry_map()

    editable = permissions.staff_office_keys(request.user)



    def _number(text):

        try:

            return float(str(text).replace(',', '').strip())

        except (TypeError, ValueError):

            return None



    can_edit_tab = 'utpras' in editable

    data['section_badge_editable'] = can_edit_tab

    data['can_edit_utpras'] = can_edit_tab

    data['edit_url'] = (
        f"{reverse('utpras_edit')}?{urlencode({'next': request.path})}"
        if can_edit_tab
        else ''
    )
    data['edit_label'] = 'Edit UTPRAS data' if can_edit_tab else ''



    view = data['views'][active_tab]

    section = view['section']

    section['badge'] = 'Editable' if can_edit_tab else 'Restricted'

    section['icon'] = 'fa-pen-to-square' if can_edit_tab else 'fa-shield-halved'



    def _annotate_table(card, dataset_key):

        meta = get_dataset('utpras', dataset_key)

        card['columns'] = meta.get('columns', []) if meta else []

        _annotate(card, entries, editable, request, 'utpras', dataset_key, None)

        can_show_rows = card['can_edit'] or card.get('public_preview')

        source_rows = card['rows'] if can_show_rows else []

        card['table_rows'] = [_row_cells(row, card['columns']) for row in source_rows]

        card['total_rows'] = len(source_rows)

        return source_rows



    if active_tab == 'registered-programs':

        rows = _annotate_table(view['dataset'], 'registered_programs')

        sectors = _annotate_table(view['sectors'], 'industry_sectors')

        # If the stored rows were parsed before status aliases (e.g. CTPR),

        # re-read from the uploaded workbook so WTR/NTR shows.

        if rows and not any(str(r.get('status', '')).strip() for r in rows):

            entry = entries.get(('utpras', 'registered_programs'))

            meta = get_dataset('utpras', 'registered_programs')

            if entry and entry.workbook and meta:

                try:

                    with entry.workbook.open('rb') as workbook_file:

                        rows = excel.read_rows(workbook_file, meta.get('columns', []))

                except Exception:

                    rows = rows

                if rows:

                    view['dataset']['rows'] = rows

                    can_show_rows = view['dataset']['can_edit'] or view['dataset'].get('public_preview')

                    source_rows = rows if can_show_rows else []

                    view['dataset']['table_rows'] = [_row_cells(row, view['dataset']['columns']) for row in source_rows]

                    view['dataset']['total_rows'] = len(source_rows)

        # counts / normalize status display (WTR or NTR)

        total = len(rows)

        wtr = 0

        ntr = 0

        for index, row in enumerate(rows):

            raw = str(row.get('status', '')).strip()

            status = raw.upper()

            normalized = raw

            if status == 'WTR' or 'WITH TRAINING REGULATION' in status:

                normalized = 'WTR'

                wtr += 1

            elif status == 'NTR' or 'NO TRAINING REGULATION' in status:

                normalized = 'NTR'

                ntr += 1

            if index < len(view['dataset']['table_rows']):

                for cell in view['dataset']['table_rows'][index]:

                    if cell.get('key') == 'status':

                        cell['value'] = normalized

        view['stats'][0]['value'] = str(total)

        view['stats'][1]['value'] = str(wtr)

        view['stats'][2]['value'] = str(ntr)

        if len(view['stats']) > 3:
            sector_total = sum(1 for row in sectors if str(row.get('sector', '')).strip())
            view['stats'][3]['value'] = str(sector_total)



        # Program status chart (WTR/NTR).

        chart_total = wtr + ntr

        chart_items = []

        if chart_total > 0:

            for label, value, color in [('WTR', wtr, '#4169e1'), ('NTR', ntr, '#9cb6f5')]:

                pct = (value / chart_total * 100)

                chart_items.append({

                    'label': label,

                    'count_display': str(value),

                    'percent': round(pct, 1),

                    'percent_display': str(int(pct)) if float(f"{pct:.1f}") == int(pct) else f"{pct:.1f}",

                    'width': f"{pct:.2f}",

                    'color': color,

                })

        view['program_chart'] = {

            'items': chart_items,

            'total': str(chart_total),

        }



        view['dataset']['table_preview_rows'] = view['dataset']['table_rows'][:10]



        # Sector chart (preview respects permissions).

        sector_rows = view['sectors']['rows'] if (view['sectors']['can_edit'] or view['sectors'].get('public_preview')) else []

        chart_rows = []

        chart_total = 0

        palette = [
            '#3b6fd4',
            '#e05252',
            '#2da86a',
            '#f0a032',
            '#7b5ea7',
            '#1ea9c1',
            '#e07b54',
            '#4b9be8',
            '#8c6b4f',
            '#d45d8a',
            '#5a8f3e',
            '#6c7a89',
        ]

        for row in sector_rows:

            name = str(row.get('sector', '')).strip()

            value = _number(row.get('programs'))

            if not name or value is None or value <= 0:

                continue

            chart_rows.append({'label': name, 'value': value})

            chart_total += value

        start = 0.0

        for i, item in enumerate(chart_rows):

            pct = (item['value'] / chart_total * 100) if chart_total else 0

            item['percent'] = round(pct, 1)

            item['percent_display'] = str(int(item['percent'])) if float(item['percent']).is_integer() else f"{item['percent']:.1f}"

            item['count_display'] = str(int(item['value'])) if float(item['value']).is_integer() else str(item['value'])

            item['color'] = palette[i % len(palette)]

            item['start'] = round(start, 4)

            item['end'] = round(start + pct, 4)

            start += pct

        view['sectors']['chart_items'] = chart_rows

        view['sectors']['chart_total'] = str(int(chart_total)) if chart_total and float(chart_total).is_integer() else (str(chart_total) if chart_total else '0')

        view['sectors']['chart_style'] = 'background: conic-gradient(' + ', '.join(

            f"{item['color']} {item['start']:.2f}% {item['end']:.2f}%" for item in chart_rows

        ) + ');' if chart_rows else ''

    elif active_tab == 'mcc-rpl':

        # Prefer separate MCC/RPL datasets; fall back to legacy combined dataset.

        mcc_rows = _annotate_table(view['mcc_dataset'], 'mcc')

        rpl_rows = _annotate_table(view['rpl_dataset'], 'rpl')

        combined_rows = _annotate_table(view['dataset'], 'mcc_rpl')



        has_split = bool(entries.get(('utpras', 'mcc')) or entries.get(('utpras', 'rpl')))



        def _status_kind(row):

            raw = str(row.get('certificate_status', '') or row.get('status', '')).strip().upper()

            if 'RPL' in raw:

                return 'rpl'

            if 'MCC' in raw:

                return 'mcc'

            return ''



        if has_split:

            mcc_source = mcc_rows

            rpl_source = rpl_rows

            # If a split dataset was not provided, infer from legacy rows.

            if not mcc_source and not rpl_source:

                for row in combined_rows:

                    kind = _status_kind(row)

                    if kind == 'rpl':

                        rpl_rows.append(row)

                    elif kind == 'mcc':

                        mcc_rows.append(row)

                mcc_source = mcc_rows

                rpl_source = rpl_rows

            mcc_table_rows = [_row_cells(row, view['mcc_dataset']['columns']) for row in mcc_source]

            rpl_table_rows = [_row_cells(row, view['rpl_dataset']['columns']) for row in rpl_source]

            for row in mcc_table_rows:

                for cell in row:

                    if cell.get('key') == 'certificate_status' and not str(cell.get('value', '')).strip():

                        cell['value'] = 'MCC'

            for index, row in enumerate(rpl_table_rows, start=1):

                has_number = False

                for cell in row:

                    if cell.get('key') == 'number':

                        has_number = True

                        if not str(cell.get('value', '')).strip():

                            cell['value'] = str(index)

                if not has_number:

                    # fallback for schemas without explicit number column

                    pass

                for cell in row:

                    if cell.get('key') == 'certificate_status' and not str(cell.get('value', '')).strip():

                        cell['value'] = 'RPL'

            mcc_count = len(mcc_source)

            rpl_count = len(rpl_source)

            total = mcc_count + rpl_count

            other_table_rows = []

        else:

            # Legacy combined dataset: split by status.

            rows = combined_rows

            meta = get_dataset('utpras', 'mcc_rpl')

            entry = entries.get(('utpras', 'mcc_rpl'))

            expected_keys = [c['key'] for c in (meta.get('columns', []) if meta else [])]

            if rows and entry and entry.workbook and meta and any(k not in rows[0] for k in expected_keys):

                try:

                    with entry.workbook.open('rb') as workbook_file:

                        rows = excel.read_rows(workbook_file, meta.get('columns', []))

                except Exception:

                    rows = rows

                else:

                    view['dataset']['rows'] = rows

                    can_show_rows = view['dataset']['can_edit'] or view['dataset'].get('public_preview')

                    source_rows = rows if can_show_rows else []

                    view['dataset']['table_rows'] = [_row_cells(row, view['dataset']['columns']) for row in source_rows]

                    view['dataset']['total_rows'] = len(source_rows)

            mcc_count = 0

            rpl_count = 0

            mcc_table_rows = []

            rpl_table_rows = []

            other_table_rows = []

            for index, row in enumerate(rows):

                kind = _status_kind(row)

                table_row = view['dataset']['table_rows'][index] if index < len(view['dataset']['table_rows']) else _row_cells(row, view['dataset']['columns'])

                for cell in table_row:

                    if cell.get('key') in ('certificate_status', 'status'):

                        if kind == 'mcc':

                            cell['value'] = 'MCC'

                        elif kind == 'rpl':

                            cell['value'] = 'RPL'

                if kind == 'mcc':

                    mcc_count += 1

                    mcc_table_rows.append(table_row)

                elif kind == 'rpl':

                    rpl_count += 1

                    rpl_table_rows.append(table_row)

                else:

                    other_table_rows.append(table_row)

            if not mcc_table_rows and not rpl_table_rows and other_table_rows:

                mcc_table_rows = other_table_rows

                other_table_rows = []

            total = len(rows)



        view['stats'][0]['value'] = str(total)

        view['stats'][1]['value'] = str(mcc_count)

        view['stats'][2]['value'] = str(rpl_count)



        chart_total = mcc_count + rpl_count

        chart_items = []

        max_value = max(mcc_count, rpl_count) or 1

        for label, value, color in [('MCC', mcc_count, '#4169e1'), ('RPL', rpl_count, '#9cb6f5')]:

            pct = (value / chart_total * 100) if chart_total else 0

            chart_items.append({

                'label': label,

                'count_display': str(value),

                'percent': round(pct, 1),

                'percent_display': str(int(pct)) if float(f"{pct:.1f}") == int(pct) else f"{pct:.1f}",

                'width': f"{pct:.2f}",

                'bar_height': f"{(value / max_value * 100):.2f}",

                'color': color,

            })

        start = 0.0

        slices = []

        for item in chart_items:

            end = start + float(item['percent'])

            slices.append(

                f"{item['color']} {start:.2f}% {end:.2f}%"

            )

            start = end

        chart_style = (

            'background: conic-gradient(' + ', '.join(slices) + ');'

            if chart_items

            else 'background: conic-gradient(rgba(65,105,225,0.12) 0 100%);'

        )

        view['program_chart'] = {

            'items': chart_items,

            'total': str(chart_total),

            'has_data': chart_total > 0,

            'style': chart_style,

        }

        view['dataset']['table_preview_rows'] = view['dataset']['table_rows'][:10]

        view['mcc_table_rows'] = mcc_table_rows

        view['rpl_table_rows'] = rpl_table_rows

        view['other_table_rows'] = other_table_rows

        view['mcc_preview_rows'] = mcc_table_rows[:10]

        view['rpl_preview_rows'] = rpl_table_rows[:10]

        view['other_preview_rows'] = other_table_rows[:10]

        view['mcc_dataset']['total_rows'] = len(mcc_table_rows)

        view['rpl_dataset']['total_rows'] = len(rpl_table_rows)

        view['mcc_dataset']['can_edit'] = view['mcc_dataset'].get('can_edit') or view['dataset'].get('can_edit')

        view['rpl_dataset']['can_edit'] = view['rpl_dataset'].get('can_edit') or view['dataset'].get('can_edit')

        view['mcc_dataset']['can_preview'] = view['mcc_dataset'].get('can_preview') or view['mcc_dataset'].get('can_edit') or view['dataset'].get('can_preview')

        view['rpl_dataset']['can_preview'] = view['rpl_dataset'].get('can_preview') or view['rpl_dataset'].get('can_edit') or view['dataset'].get('can_preview')

    elif active_tab == 'registered-diploma':

        rows = _annotate_table(view['dataset'], 'registered_diploma')

        meta = get_dataset('utpras', 'registered_diploma')

        entry = entries.get(('utpras', 'registered_diploma'))

        expected_keys = [c['key'] for c in (meta.get('columns', []) if meta else [])]

        if rows and entry and entry.workbook and meta and any(k not in rows[0] for k in expected_keys):

            try:

                with entry.workbook.open('rb') as workbook_file:

                    rows = excel.read_rows(workbook_file, meta.get('columns', []))

            except Exception:

                rows = rows

            else:

                view['dataset']['rows'] = rows

                can_show_rows = view['dataset']['can_edit'] or view['dataset'].get('public_preview')

                source_rows = rows if can_show_rows else []

                view['dataset']['table_rows'] = [_row_cells(row, view['dataset']['columns']) for row in source_rows]

                view['dataset']['total_rows'] = len(source_rows)

        view['count']['value'] = str(len(rows))



        # Registered diploma chart: one bar per year issued.

        year_counts = {}

        for row in rows:

            issued = str(row.get('date_issued', '')).strip()

            year = issued[:4] if issued[:4].isdigit() else 'No date'

            year_counts[year] = year_counts.get(year, 0) + 1

        ordered = sorted(

            year_counts.items(),

            key=lambda item: (item[0] == 'No date', item[0]),

        )

        chart_total = len(rows)

        palette = ['#4169e1', '#5b8def', '#2f55c8', '#7ea3f2', '#1f3f99', '#89b5ff']

        chart_items = []

        for index, (label, value) in enumerate(ordered):

            pct = (value / chart_total * 100) if chart_total else 0

            chart_items.append({

                'label': label,

                'count_display': str(value),

                'percent': round(pct, 1),

                'percent_display': str(int(pct)) if float(f"{pct:.1f}") == int(pct) else f"{pct:.1f}",

                'width': f"{pct:.2f}",

                'color': palette[index % len(palette)],

            })

        view['diploma_chart'] = {'items': chart_items, 'total': str(chart_total)}



    return render(

        request,

        'pages/utpras.html',

        {

            'utpras': data,

            'active_tab': active_tab,

            'active_view': view,

            'sheet_watch': _sheet_watch(),

        },

    )





@never_cache

def compliance_audit(request, tab=None):

    """Render the Compliance Audit workspace; each dataset tab has its own URL."""

    autosync.refresh_linked_sheets(ttl=autosync.PAGE_SYNC_TTL)

    data = deepcopy(COMPLIANCE_AUDIT)

    active_tab = tab or data['default_tab']

    entries = entry_map()

    editable = permissions.staff_office_keys(request.user)

    audit_names = {'assessment': 'Assessment', 'utpras': 'UTPRAS'}

    editable_audit = [

        audit_names[office_key]

        for office_key in ('assessment', 'utpras')

        if permissions.can_edit_office(request.user, office_key)

    ]

    data['can_edit_audit'] = bool(editable_audit)

    data['edit_label'] = (

        f"Edit {' & '.join(editable_audit)}" if editable_audit else ''

    )

    data['edit_url'] = (

        f"{reverse('compliance_audit_edit')}?{urlencode({'next': request.path})}"

        if editable_audit

        else ''

    )



    def _number(text):

        try:

            return float(str(text).replace(',', '').strip())

        except (TypeError, ValueError):

            return None



    can_edit_tab = active_tab in editable

    data['section']['badge'] = 'Editable' if can_edit_tab else 'Restricted'

    data['section']['icon'] = (

        'fa-pen-to-square' if can_edit_tab else 'fa-shield-halved'

    )



    office_key = active_tab

    if office_key == 'assessment':

        cards = data['assessment']

    else:

        cards = {

            'coverage': data['coverage'],

            'count': data['count'],

            'dataset': data['dataset'],

            'distribution': data['distribution'],

        }



    for key in ('coverage', 'count', 'dataset', 'distribution'):

        meta = get_dataset(office_key, key)

        card = cards[key]

        card['columns'] = meta.get('columns', []) if meta else []

        _annotate(

            card,

            entries,

            editable,

            request,

            office_key,

            key,

            None if card['columns'] else 'value',

        )

        can_show_rows = card['can_edit'] or card.get('public_preview')

        source_rows = card['rows'] if can_show_rows else []

        card['table_rows'] = [

            _row_cells(row, card['columns']) for row in source_rows

        ]

        card['total_rows'] = len(source_rows)



    count = cards['count']

    dataset = cards['dataset']

    dataset_has_data = bool(dataset['total_rows'])

    if (dataset['can_edit'] or dataset.get('public_preview')) and dataset_has_data:

        count['value'] = str(dataset['total_rows'])

    elif dataset['can_edit'] or dataset.get('public_preview'):

        count['value'] = '0'



    distribution = cards['distribution']

    dist_rows = []

    dist_total = 0

    can_show_dist = distribution['can_edit'] or distribution.get('public_preview')

    source_dist_rows = distribution['rows']

    # UTPRAS/Assessment use one uploaded workbook (dataset). Derive distribution from dataset rows.

    if office_key in ('utpras', 'assessment'):

        if dataset_has_data and can_show_dist:

            source_dist_rows = [

                {'year': row.get('year', ''), 'count': row.get('qualification', row.get('program', ''))}

                for row in dataset['rows']

            ]

        else:

            source_dist_rows = []

    if can_show_dist:

        numeric_rows = []

        grouped = {}

        order = []

        for row in source_dist_rows:

            year = str(row.get('year', '')).strip()

            if not year:

                continue

            value = _number(row.get('count'))

            if value is not None:

                numeric_rows.append((year, value))

                continue

            name = str(row.get('count', '')).strip()

            if name:

                if year not in grouped:

                    grouped[year] = 0

                    order.append(year)

                grouped[year] += 1



        rows_to_use = numeric_rows

        if not rows_to_use and grouped:

            rows_to_use = [(year, grouped[year]) for year in order]



        for year, value in rows_to_use:

            dist_total += value

            dist_rows.append({

                'year': year or 'ΓÇö',

                'count': value,

                'count_display': str(int(value)) if float(value).is_integer() else str(value),

            })

    for row in dist_rows:

        percent = (row['count'] / dist_total * 100) if dist_total else 0

        row['percent'] = round(percent, 1)

        row['percent_display'] = (

            str(int(row['percent'])) if float(row['percent']).is_integer() else f"{row['percent']:.1f}"

        )

        row['width'] = f"{percent:.2f}"

        row['share_label'] = f"{row['count_display']} of {str(int(dist_total)) if dist_total and float(dist_total).is_integer() else str(dist_total)}"



    top_row = max(dist_rows, key=lambda item: item['count']) if dist_rows else None

    distribution['bars'] = dist_rows

    distribution['bar_total'] = (

        str(int(dist_total)) if dist_total and float(dist_total).is_integer() else (str(dist_total) if dist_total else '0')

    )

    distribution['bar_year_count'] = len(dist_rows)

    distribution['top_year'] = top_row['year'] if top_row else 'ΓÇö'

    distribution['top_count'] = top_row['count_display'] if top_row else '0'

    distribution['top_percent'] = top_row['percent_display'] if top_row else '0'

    distribution['has_bars'] = bool(dist_rows)



    # Expose active tab cards under the same keys the template expects.

    data['coverage'] = cards['coverage']

    data['count'] = cards['count']

    data['dataset'] = cards['dataset']

    data['distribution'] = cards['distribution']



    return render(

        request,

        'pages/compliance_audit.html',

        {

            'compliance_audit': data,

            'active_tab': active_tab,

            'sheet_watch': _sheet_watch(),

        },

    )





AUDIT_DATASETS = (('assessment', 'dataset'), ('utpras', 'dataset'))

UTPRAS_EDIT_DATASETS = (
    ('utpras', 'registered_programs'),
    ('utpras', 'industry_sectors'),
    ('utpras', 'mcc'),
    ('utpras', 'rpl'),
    ('utpras', 'registered_diploma'),
)

REGISTRAR_EDIT_DATASETS = (
    ('programs', 'status'),
    ('monitoring', 'monitoring'),
    ('scholarship', 'slots'),
)

SPECIAL_CLIENTS_EDIT_DATASETS = (
    ('special-clients', 'client_groups'),
)





@login_required

@never_cache

def compliance_audit_edit(request):

    """Edit the Assessment and UTPRAS audit datasets from one screen.



    One Edit button on the Compliance Audit page opens this editor. A single

    workbook (one worksheet per dataset) or one Google Sheet link updates both

    tabs, so a spreadsheet that holds Assessment and UTPRAS worksheets can be

    synced once. Accounts that can edit only one office see and update only

    that office's dataset.

    """

    pairs = []

    for office_key, dataset_key in AUDIT_DATASETS:

        if not permissions.can_edit_office(request.user, office_key):

            continue

        meta = get_dataset(office_key, dataset_key)

        office = Office.objects.filter(key=office_key).first()

        if meta is None or office is None:

            continue

        entry = DatasetEntry.objects.filter(

            office=office,

            key=dataset_key,

        ).first()

        pairs.append(

            {

                'office': office,

                'meta': meta,

                'entry': entry,

            }

        )



    if not pairs:

        raise PermissionDenied



    linked = [

        pair['entry']

        for pair in pairs

        if pair['entry'] is not None and pair['entry'].sheet_url

    ]

    if request.method == 'GET' and linked:

        autosync.refresh_linked_sheets(

            entries=linked,

            ttl=autosync.PAGE_SYNC_TTL,

        )



    next_url = request.POST.get('next') or request.GET.get('next') or ''

    next_allowed = bool(next_url) and url_has_allowed_host_and_scheme(

        next_url,

        allowed_hosts={request.get_host()},

    )

    redirect_to = next_url if next_allowed else reverse('compliance_audit')

    metas = [pair['meta'] for pair in pairs]



    def _render(upload_form=None, sheet_form=None):

        if upload_form is None:

            upload_form = ComplianceAuditWorkbookForm(

                datasets=metas,

                workbook_help=(

                    'Add the Assessment and UTPRAS worksheets to one .xlsx file, '

                    'then upload it here.'

                ),

            )

        if sheet_form is None:

            sheet_form = DatasetSheetForm(

                initial={

                    'sheet_url': next(

                        (

                            pair['entry'].sheet_url

                            for pair in pairs

                            if pair['entry'] and pair['entry'].sheet_url

                        ),

                        '',

                    )

                }

            )

        return render(

            request,

            'pages/compliance_audit_edit.html',

            {

                'pairs': pairs,

                'upload_form': upload_form,

                'sheet_form': sheet_form,

                'next': next_url if next_allowed else '',

                'back_url': redirect_to,

            },

        )



    if request.method == 'POST' and request.POST.get('action') == 'disconnect_sheet':

        any_linked = any(pair['entry'] is not None and pair['entry'].sheet_url for pair in pairs)
        for pair in pairs:
            entry = pair['entry']
            if entry is None:
                continue
            # Clear linked sheets; also clean up stale workbook/data left by older
            # disconnect logic (sheet already unlinked but workbook still attached).
            if entry.sheet_url or (not any_linked and (entry.workbook or entry.rows or entry.value)):
                if entry.workbook:
                    entry.workbook.delete(save=False)
                entry.workbook = None
                entry.workbook_name = ''
                entry.sheet_url = ''
                entry.sheet_tab = ''
                entry.sheet_synced_at = None
                entry.value = ''
                entry.rows = []
                entry.updated_by = request.user
                entry.save()

        return redirect(redirect_to)



    if request.method == 'POST' and request.POST.get('action') == 'remove_workbook':

        for pair in pairs:

            entry = pair['entry']

            if entry is None:

                continue

            if entry.workbook:

                entry.workbook.delete(save=False)

            entry.workbook = None

            entry.workbook_name = ''

            entry.sheet_url = ''

            entry.sheet_tab = ''

            entry.sheet_synced_at = None

            entry.value = ''

            entry.rows = []

            entry.note = ''

            entry.updated_by = request.user

            entry.save()

        return redirect(redirect_to)



    if request.method == 'POST' and request.POST.get('action') == 'sync_sheet':

        sheet_form = DatasetSheetForm(request.POST)

        if sheet_form.is_valid():

            sheet_url = sheet_form.cleaned_data['sheet_url']

            try:

                buffer = sheets.fetch_workbook(sheet_url)

                parsed = {}

                for pair in pairs:

                    meta = pair['meta']

                    try:

                        parsed[(meta['office'], meta['key'])] = sheets.parse_workbook(

                            meta,

                            BytesIO(buffer.getvalue()),

                        )

                    except ValueError as error:

                        raise ValueError(

                            f'{meta["label"]}: {error}'

                        ) from None

            except ValueError as error:

                sheet_form.add_error('sheet_url', str(error))

            else:

                synced_at = timezone.now()

                for pair in pairs:

                    meta = pair['meta']

                    entry = pair['entry']

                    if entry is None:

                        entry = DatasetEntry(

                            office=pair['office'],

                            key=meta['key'],

                        )

                    if entry.workbook:

                        entry.workbook.delete(save=False)

                    entry.workbook = None

                    entry.workbook_name = ''

                    data = parsed[(meta['office'], meta['key'])]

                    entry.value = ''

                    entry.rows = data['rows']

                    entry.sheet_url = sheet_url

                    entry.sheet_tab = data['sheet'] or ''

                    entry.sheet_synced_at = synced_at

                    entry.updated_by = request.user

                    entry.save()

                return redirect(redirect_to)

        return _render(sheet_form=sheet_form)



    if request.method == 'POST':

        upload_form = ComplianceAuditWorkbookForm(

            request.POST,

            request.FILES,

            datasets=metas,

        )

        if upload_form.is_valid():

            uploaded = upload_form.cleaned_data['workbook']

            data = uploaded.read()

            filename = Path(uploaded.name).name

            for pair in pairs:

                meta = pair['meta']

                entry = pair['entry']

                if entry is None:

                    entry = DatasetEntry(

                        office=pair['office'],

                        key=meta['key'],

                    )

                if entry.workbook:

                    entry.workbook.delete(save=False)

                entry.workbook.save(filename, ContentFile(data), save=False)

                entry.workbook_name = filename

                entry.value = ''

                entry.rows = upload_form.parsed[(meta['office'], meta['key'])]['rows']

                entry.note = upload_form.cleaned_data['note']

                entry.sheet_url = ''

                entry.sheet_tab = ''

                entry.sheet_synced_at = None

                entry.updated_by = request.user

                entry.save()

            return redirect(redirect_to)

        return _render(upload_form=upload_form)



    return _render()





@login_required

@never_cache


@login_required
@never_cache
def registrar_edit(request):
    """Edit Programs workspace datasets from one screen."""
    pairs = []
    for office_key, dataset_key in REGISTRAR_EDIT_DATASETS:
        if not permissions.can_edit_office(request.user, office_key):
            continue
        meta = get_dataset(office_key, dataset_key)
        office = Office.objects.filter(key=office_key).first()
        if meta is None or office is None:
            continue
        entry = DatasetEntry.objects.filter(office=office, key=dataset_key).first()
        meta = dict(meta)
        meta['office'] = office_key
        if meta.get('fields') and entry and entry.rows:
            meta['field_values'] = {row.get('key'): row.get('value', '') for row in entry.rows if row.get('key')}
        pairs.append({'office': office, 'meta': meta, 'entry': entry})

    if not pairs:
        raise PermissionDenied

    linked = [p['entry'] for p in pairs if p['entry'] is not None and p['entry'].sheet_url]
    if request.method == 'GET' and linked:
        autosync.refresh_linked_sheets(entries=linked, ttl=autosync.PAGE_SYNC_TTL)

    next_url = request.POST.get('next') or request.GET.get('next') or ''
    next_allowed = bool(next_url) and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()})
    redirect_to = next_url if next_allowed else reverse('registrar')
    metas = [p['meta'] for p in pairs]

    def _render(upload_form=None, sheet_form=None):
        if upload_form is None:
            upload_form = MultiDatasetWorkbookForm(datasets=metas, workbook_help="Choose a saved .xlsx file for the Programs workspace, then upload it here.")
        if sheet_form is None:
            initial = {}
            for pair in pairs:
                entry = pair['entry']
                if entry is not None and entry.sheet_url:
                    initial = {'sheet_url': entry.sheet_url}
                    break
            sheet_form = DatasetSheetForm(initial=initial)
        return render(request, 'pages/registrar_edit.html', {
            'pairs': pairs, 'sheet_form': sheet_form,
            'has_linked_sheet': any(p['entry'] is not None and p['entry'].sheet_url for p in pairs),
            'upload_form': upload_form, 'next': next_url if next_allowed else '', 'back_url': redirect_to,
        })

    def _clear_entry(entry, *, clear_data=True):
        if entry is None: return
        if entry.workbook: entry.workbook.delete(save=False)
        entry.workbook = None; entry.workbook_name = ''; entry.sheet_url = ''; entry.sheet_tab = ''; entry.sheet_synced_at = None
        if clear_data: entry.value = ''; entry.rows = []
        entry.updated_by = request.user; entry.save()

    if request.method == 'POST' and request.POST.get('action') == 'disconnect_sheet':
        for p in pairs:
            e = p['entry']
            if e is None:
                continue
            if e.sheet_url or e.workbook or e.rows or e.value:
                _clear_entry(e)
        return redirect(redirect_to)

    if request.method == 'POST' and request.POST.get('action') == 'remove_workbook':
        for p in pairs:
            e = p['entry']
            if e is None: continue
            _clear_entry(e); e.note = ''; e.save(update_fields=('note', 'updated_at'))
        return redirect(redirect_to)

    if request.method == 'POST' and request.POST.get('action') == 'sync_sheet':
        sheet_form = DatasetSheetForm(request.POST)
        if sheet_form.is_valid():
            sheet_url = sheet_form.cleaned_data['sheet_url']
            try:
                buffer = sheets.fetch_workbook(sheet_url)
                parsed = {}
                for pair in pairs:
                    meta = pair['meta']; entry = pair['entry']
                    try:
                        field_values = {row.get('key'): row.get('value', '') for row in (entry.rows if entry and meta.get('fields') else []) if row.get('key')}
                        parsed[(meta['office'], meta['key'])] = sheets.parse_workbook(meta, BytesIO(buffer.getvalue()), field_values=field_values)
                    except ValueError as error:
                        raise ValueError(f"{meta['label']}: {error}") from None
            except ValueError as error:
                sheet_form.add_error('sheet_url', str(error))
            else:
                synced_at = timezone.now()
                for pair in pairs:
                    meta = pair['meta']; entry = pair['entry']
                    if entry is None: entry = DatasetEntry(office=pair['office'], key=meta['key'])
                    if entry.workbook: entry.workbook.delete(save=False)
                    entry.workbook = None; entry.workbook_name = ''
                    data = parsed[(meta['office'], meta['key'])]
                    if meta.get('fields'):
                        entry.value = ''; entry.rows = [{'key': f['key'], 'value': data['fields'].get(f['key'], '')} for f in meta['fields']]
                    elif meta.get('columns'):
                        entry.value = ''; entry.rows = data['rows']
                    else:
                        entry.value = data.get('value', ''); entry.rows = []
                    entry.sheet_url = sheet_url; entry.sheet_tab = data.get('sheet') or ''; entry.sheet_synced_at = synced_at
                    entry.updated_by = request.user; entry.save()
                return redirect(redirect_to)
        return _render(sheet_form=sheet_form)

    if request.method == 'POST':
        upload_form = MultiDatasetWorkbookForm(request.POST, request.FILES, datasets=metas, workbook_help="Choose a saved .xlsx file for the Programs workspace, then upload it here.")
        if upload_form.is_valid():
            uploaded = upload_form.cleaned_data['workbook']; data = uploaded.read(); filename = Path(uploaded.name).name
            for pair in pairs:
                meta = pair['meta']; entry = pair['entry']
                if entry is None: entry = DatasetEntry(office=pair['office'], key=meta['key'])
                if entry.workbook: entry.workbook.delete(save=False)
                entry.workbook.save(filename, ContentFile(data), save=False); entry.workbook_name = filename
                parsed = upload_form.parsed[(meta['office'], meta['key'])]
                if meta.get('fields'):
                    entry.value = ''; entry.rows = [{'key': f['key'], 'value': parsed['rows'].get(f['key'], '')} for f in meta['fields']]
                elif meta.get('columns'):
                    entry.value = ''; entry.rows = parsed['rows']
                else:
                    entry.value = parsed.get('value', ''); entry.rows = []
                entry.note = upload_form.cleaned_data['note']; entry.sheet_url = ''; entry.sheet_tab = ''; entry.sheet_synced_at = None
                entry.updated_by = request.user; entry.save()
            return redirect(redirect_to)
        return _render(upload_form=upload_form)
    return _render()


@login_required
@never_cache
def special_clients_edit(request):
    """Edit Special Clients datasets from one screen."""
    pairs = []
    for office_key, dataset_key in SPECIAL_CLIENTS_EDIT_DATASETS:
        if not permissions.can_edit_office(request.user, office_key):
            continue
        meta = get_dataset(office_key, dataset_key)
        office = Office.objects.filter(key=office_key).first()
        if meta is None or office is None:
            continue
        entry = DatasetEntry.objects.filter(office=office, key=dataset_key).first()
        meta = dict(meta)
        meta['office'] = office_key
        pairs.append({'office': office, 'meta': meta, 'entry': entry})

    if not pairs:
        raise PermissionDenied

    linked = [p['entry'] for p in pairs if p['entry'] is not None and p['entry'].sheet_url]
    if request.method == 'GET' and linked:
        autosync.refresh_linked_sheets(entries=linked, ttl=autosync.PAGE_SYNC_TTL)

    next_url = request.POST.get('next') or request.GET.get('next') or ''
    next_allowed = bool(next_url) and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()})
    redirect_to = next_url if next_allowed else reverse('special_clients')
    metas = [p['meta'] for p in pairs]

    def _render(upload_form=None, sheet_form=None):
        if upload_form is None:
            upload_form = MultiDatasetWorkbookForm(datasets=metas, workbook_help="Choose a saved .xlsx file for Special Clients, then upload it here.")
        if sheet_form is None:
            initial = {}
            for pair in pairs:
                entry = pair['entry']
                if entry is not None and entry.sheet_url:
                    initial = {'sheet_url': entry.sheet_url}
                    break
            sheet_form = DatasetSheetForm(initial=initial)
        return render(request, 'pages/special_clients_edit.html', {
            'pairs': pairs, 'sheet_form': sheet_form,
            'has_linked_sheet': any(p['entry'] is not None and p['entry'].sheet_url for p in pairs),
            'upload_form': upload_form, 'next': next_url if next_allowed else '', 'back_url': redirect_to,
        })

    def _clear_entry(entry, *, clear_data=True):
        if entry is None: return
        if entry.workbook: entry.workbook.delete(save=False)
        entry.workbook = None; entry.workbook_name = ''; entry.sheet_url = ''; entry.sheet_tab = ''; entry.sheet_synced_at = None
        if clear_data: entry.value = ''; entry.rows = []
        entry.updated_by = request.user; entry.save()

    if request.method == 'POST' and request.POST.get('action') == 'disconnect_sheet':
        for p in pairs:
            e = p['entry']
            if e is None:
                continue
            if e.sheet_url or e.workbook or e.rows or e.value:
                _clear_entry(e)
        return redirect(redirect_to)

    if request.method == 'POST' and request.POST.get('action') == 'remove_workbook':
        for p in pairs:
            e = p['entry']
            if e is None: continue
            _clear_entry(e); e.note = ''; e.save(update_fields=('note', 'updated_at'))
        return redirect(redirect_to)

    if request.method == 'POST' and request.POST.get('action') == 'sync_sheet':
        sheet_form = DatasetSheetForm(request.POST)
        if sheet_form.is_valid():
            sheet_url = sheet_form.cleaned_data['sheet_url']
            try:
                buffer = sheets.fetch_workbook(sheet_url)
                parsed = {}
                for pair in pairs:
                    meta = pair['meta']; entry = pair['entry']
                    try:
                        field_values = {row.get('key'): row.get('value', '') for row in (entry.rows if entry and meta.get('fields') else []) if row.get('key')}
                        parsed[(meta['office'], meta['key'])] = sheets.parse_workbook(meta, BytesIO(buffer.getvalue()), field_values=field_values)
                    except ValueError as error:
                        raise ValueError(f"{meta['label']}: {error}") from None
            except ValueError as error:
                sheet_form.add_error('sheet_url', str(error))
            else:
                synced_at = timezone.now()
                for pair in pairs:
                    meta = pair['meta']; entry = pair['entry']
                    if entry is None: entry = DatasetEntry(office=pair['office'], key=meta['key'])
                    if entry.workbook: entry.workbook.delete(save=False)
                    entry.workbook = None; entry.workbook_name = ''
                    data = parsed[(meta['office'], meta['key'])]
                    if meta.get('fields'):
                        entry.value = ''; entry.rows = [{'key': f['key'], 'value': data['fields'].get(f['key'], '')} for f in meta['fields']]
                    elif meta.get('columns'):
                        entry.value = ''; entry.rows = data['rows']
                    else:
                        entry.value = data.get('value', ''); entry.rows = []
                    entry.sheet_url = sheet_url; entry.sheet_tab = data.get('sheet') or ''; entry.sheet_synced_at = synced_at
                    entry.updated_by = request.user; entry.save()
                return redirect(redirect_to)
        return _render(sheet_form=sheet_form)

    if request.method == 'POST':
        upload_form = MultiDatasetWorkbookForm(request.POST, request.FILES, datasets=metas, workbook_help="Choose a saved .xlsx file for Special Clients, then upload it here.")
        if upload_form.is_valid():
            uploaded = upload_form.cleaned_data['workbook']; data = uploaded.read(); filename = Path(uploaded.name).name
            for pair in pairs:
                meta = pair['meta']; entry = pair['entry']
                if entry is None: entry = DatasetEntry(office=pair['office'], key=meta['key'])
                if entry.workbook: entry.workbook.delete(save=False)
                entry.workbook.save(filename, ContentFile(data), save=False); entry.workbook_name = filename
                parsed = upload_form.parsed[(meta['office'], meta['key'])]
                if meta.get('fields'):
                    entry.value = ''; entry.rows = [{'key': f['key'], 'value': parsed['rows'].get(f['key'], '')} for f in meta['fields']]
                elif meta.get('columns'):
                    entry.value = ''; entry.rows = parsed['rows']
                else:
                    entry.value = parsed.get('value', ''); entry.rows = []
                entry.note = upload_form.cleaned_data['note']; entry.sheet_url = ''; entry.sheet_tab = ''; entry.sheet_synced_at = None
                entry.updated_by = request.user; entry.save()
            return redirect(redirect_to)
        return _render(upload_form=upload_form)
    return _render()



@login_required
@never_cache
def utpras_edit(request):
    """Edit UTPRAS datasets from one screen.

    A single workbook or one Google Sheet link updates all UTPRAS datasets
    (Registered Programs, Industry Sectors, MCC, RPL, Registered Diploma),
    matching the Compliance Audit editor behavior.
    """
    pairs = []
    for office_key, dataset_key in UTPRAS_EDIT_DATASETS:
        if not permissions.can_edit_office(request.user, office_key):
            continue
        meta = get_dataset(office_key, dataset_key)
        office = Office.objects.filter(key=office_key).first()
        if meta is None or office is None:
            continue
        entry = DatasetEntry.objects.filter(office=office, key=dataset_key).first()
        meta = dict(meta)
        meta['office'] = office_key
        pairs.append({'office': office, 'meta': meta, 'entry': entry})

    if not pairs:
        raise PermissionDenied

    linked = [pair['entry'] for pair in pairs if pair['entry'] is not None and pair['entry'].sheet_url]
    if request.method == 'GET' and linked:
        autosync.refresh_linked_sheets(entries=linked, ttl=autosync.PAGE_SYNC_TTL)

    next_url = request.POST.get('next') or request.GET.get('next') or ''
    next_allowed = bool(next_url) and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()})
    redirect_to = next_url if next_allowed else reverse('utpras')
    metas = [pair['meta'] for pair in pairs]

    def _render(upload_form=None, sheet_form=None):
        if upload_form is None:
            upload_form = MultiDatasetWorkbookForm(
                datasets=metas,
                workbook_help='Choose a saved .xlsx file for UTPRAS. Each dataset reads the worksheet whose headers or labels match it.',
            )
        if sheet_form is None:
            initial = {}
            for pair in pairs:
                entry = pair['entry']
                if entry is not None and entry.sheet_url:
                    initial = {'sheet_url': entry.sheet_url}
                    break
            sheet_form = DatasetSheetForm(initial=initial)
        return render(request, 'pages/utpras_edit.html', {
            'pairs': pairs,
            'sheet_form': sheet_form,
            'has_linked_sheet': any(pair['entry'] is not None and pair['entry'].sheet_url for pair in pairs),
            'upload_form': upload_form,
            'next': next_url if next_allowed else '',
            'back_url': redirect_to,
        })

    def _clear_entry(entry, *, clear_data=True):
        if entry is None:
            return
        if entry.workbook:
            entry.workbook.delete(save=False)
        entry.workbook = None
        entry.workbook_name = ''
        entry.sheet_url = ''
        entry.sheet_tab = ''
        entry.sheet_synced_at = None
        if clear_data:
            entry.value = ''
            entry.rows = []
        entry.updated_by = request.user
        entry.save()

    if request.method == 'POST' and request.POST.get('action') == 'disconnect_sheet':
        for pair in pairs:
            entry = pair['entry']
            if entry is not None and (entry.sheet_url or entry.workbook or entry.rows or entry.value):
                _clear_entry(entry)
        # Also clear legacy combined MCC/RPL dataset if present.
        utpras_office = Office.objects.filter(key='utpras').first()
        if utpras_office is not None:
            legacy = DatasetEntry.objects.filter(office=utpras_office, key='mcc_rpl').first()
            if legacy is not None and (legacy.sheet_url or legacy.workbook or legacy.rows or legacy.value):
                if legacy.workbook:
                    legacy.workbook.delete(save=False)
                legacy.workbook = None
                legacy.workbook_name = ''
                legacy.sheet_url = ''
                legacy.sheet_tab = ''
                legacy.sheet_synced_at = None
                legacy.value = ''
                legacy.rows = []
                legacy.updated_by = request.user
                legacy.save()
        return redirect(redirect_to)

    if request.method == 'POST' and request.POST.get('action') == 'remove_workbook':
        for pair in pairs:
            entry = pair['entry']
            if entry is None:
                continue
            _clear_entry(entry)
            entry.note = ''
            entry.save(update_fields=('note', 'updated_at'))
        return redirect(redirect_to)

    if request.method == 'POST' and request.POST.get('action') == 'sync_sheet':
        sheet_form = DatasetSheetForm(request.POST)
        if sheet_form.is_valid():
            sheet_url = sheet_form.cleaned_data['sheet_url']
            try:
                buffer = sheets.fetch_workbook(sheet_url)
                parsed = {}
                for pair in pairs:
                    meta = pair['meta']
                    try:
                        field_values = {}
                        entry = pair['entry']
                        if meta.get('fields') and entry and entry.rows:
                            field_values = {row.get('key'): row.get('value', '') for row in entry.rows if row.get('key')}
                        parsed[(meta['office'], meta['key'])] = sheets.parse_workbook(
                            meta, BytesIO(buffer.getvalue()), field_values=field_values,
                        )
                    except ValueError as error:
                        raise ValueError(f"{meta['label']}: {error}") from None
            except ValueError as error:
                sheet_form.add_error('sheet_url', str(error))
            else:
                synced_at = timezone.now()
                for pair in pairs:
                    meta = pair['meta']
                    entry = pair['entry']
                    if entry is None:
                        entry = DatasetEntry(office=pair['office'], key=meta['key'])
                    if entry.workbook:
                        entry.workbook.delete(save=False)
                    entry.workbook = None
                    entry.workbook_name = ''
                    data = parsed[(meta['office'], meta['key'])]
                    if meta.get('fields'):
                        entry.value = ''
                        entry.rows = [{'key': f['key'], 'value': data['fields'].get(f['key'], '')} for f in meta['fields']]
                    elif meta.get('columns'):
                        entry.value = ''
                        entry.rows = data['rows']
                    else:
                        entry.value = data.get('value', '')
                        entry.rows = []
                    entry.sheet_url = sheet_url
                    entry.sheet_tab = data.get('sheet') or ''
                    entry.sheet_synced_at = synced_at
                    entry.updated_by = request.user
                    entry.save()
                return redirect(redirect_to)
        return _render(sheet_form=sheet_form)

    if request.method == 'POST':
        upload_form = MultiDatasetWorkbookForm(
            request.POST, request.FILES, datasets=metas,
            workbook_help='Choose a saved .xlsx file for UTPRAS. Each dataset reads the worksheet whose headers or labels match it.',
        )
        if upload_form.is_valid():
            uploaded = upload_form.cleaned_data['workbook']
            data = uploaded.read()
            filename = Path(uploaded.name).name
            for pair in pairs:
                meta = pair['meta']
                entry = pair['entry']
                if entry is None:
                    entry = DatasetEntry(office=pair['office'], key=meta['key'])
                if entry.workbook:
                    entry.workbook.delete(save=False)
                entry.workbook.save(filename, ContentFile(data), save=False)
                entry.workbook_name = filename
                parsed = upload_form.parsed[(meta['office'], meta['key'])]
                if meta.get('fields'):
                    entry.value = ''
                    entry.rows = [{'key': f['key'], 'value': parsed['rows'].get(f['key'], '')} for f in meta['fields']]
                elif meta.get('columns'):
                    entry.value = ''
                    entry.rows = parsed['rows']
                else:
                    entry.value = parsed.get('value', '')
                    entry.rows = []
                entry.note = upload_form.cleaned_data['note']
                entry.sheet_url = ''
                entry.sheet_tab = ''
                entry.sheet_synced_at = None
                entry.updated_by = request.user
                entry.save()
            return redirect(redirect_to)
        return _render(upload_form=upload_form)

    return _render()


def startup(request):

    """Render the startup/landing page."""

    return render(request, 'pages/startup.html')





def learn_more(request):

    """Render the Learn More / About RTC page."""

    return render(request, 'pages/learn_more.html')





@login_required

@never_cache

def dataset_edit(request, office_key, dataset_key):

    """Download/upload the Excel workbook that backs one office dataset."""

    meta = get_dataset(office_key, dataset_key)

    if meta is None:

        raise Http404('Unknown dataset')



    office = Office.objects.filter(key=office_key).first()

    if office is None:

        raise Http404('Unknown office')



    if not permissions.can_edit_office(request.user, office_key):

        raise PermissionDenied



    entry = DatasetEntry.objects.filter(

        office=office,

        key=dataset_key,

    ).first()



    if request.method == 'GET' and entry is not None and entry.sheet_url:

        autosync.refresh_linked_sheets(

            entries=[entry],

            ttl=autosync.PAGE_SYNC_TTL,

        )



    next_url = request.POST.get('next') or request.GET.get('next') or ''

    next_allowed = bool(next_url) and url_has_allowed_host_and_scheme(

        next_url,

        allowed_hosts={request.get_host()},

    )



    field_values = {

        row.get('key'): row.get('value', '')

        for row in (entry.rows if entry else [])

        if row.get('key')

    }



    def _workbook_sheet_names(current_entry):

        if not current_entry or not current_entry.workbook:

            return []

        try:

            from openpyxl import load_workbook

            with current_entry.workbook.open('rb') as workbook_file:

                wb = load_workbook(workbook_file, read_only=False, data_only=False)

            return list(wb.sheetnames)

        except Exception:

            return []



    sheet_form = DatasetSheetForm(

        initial={

            'sheet_url': entry.sheet_url if entry else '',

            'sheet_tab': entry.sheet_tab if entry else '',

        }

    )



    def _render_editor(form=None):

        if form is None:

            form = DatasetWorkbookForm(

                initial={'note': entry.note if entry else ''},

                columns=meta.get('columns'),

                fields=meta.get('fields'),

                field_values=field_values,

            )

        return render(

            request,

            'pages/dataset_edit.html',

            {

                'office': office,

                'dataset': meta,

                'entry': entry,

                'form': form,

                'sheet_form': sheet_form,

                'next': next_url if next_allowed else '',

                'back_url': next_url if next_allowed else reverse('home'),

                'workbook_url': reverse(

                    'dataset_workbook',

                    args=[office_key, dataset_key],

                ),

                'workbook_sheets': _workbook_sheet_names(entry),

            },

        )



    if request.method == 'POST' and request.POST.get('action') == 'disconnect_sheet':

        if entry is not None and (entry.sheet_url or entry.workbook or entry.rows or entry.value):
            if entry.workbook:
                entry.workbook.delete(save=False)
            entry.workbook = None
            entry.workbook_name = ''
            entry.sheet_url = ''
            entry.sheet_tab = ''
            entry.sheet_synced_at = None
            entry.value = ''
            entry.rows = []
            entry.updated_by = request.user
            entry.save()

        return redirect(next_url if next_allowed else 'home')



    if request.method == 'POST' and request.POST.get('action') == 'sync_sheet':

        sheet_form = DatasetSheetForm(request.POST)

        if sheet_form.is_valid():

            sheet_url = sheet_form.cleaned_data['sheet_url']

            sheet_tab = sheet_form.cleaned_data['sheet_tab']

            try:

                parsed = sheets.parse_dataset(

                    meta,

                    sheet_url,

                    field_values=field_values,

                    sheet_tab=sheet_tab,

                )

            except sheets.WorksheetError as error:

                sheet_form.add_error('sheet_tab', str(error))

            except ValueError as error:

                sheet_form.add_error('sheet_url', str(error))

            else:

                if entry is None:

                    entry = DatasetEntry(office=office, key=dataset_key)

                # The sheet becomes the source of truth: drop any uploaded

                # workbook so downloads and re-syncs cannot show stale rows.

                if entry.workbook:

                    entry.workbook.delete(save=False)

                entry.workbook = None

                entry.workbook_name = ''

                if meta.get('columns'):

                    entry.value = ''

                    entry.rows = parsed['rows']

                elif meta.get('fields'):

                    entry.value = ''

                    entry.rows = [

                        {

                            'key': field['key'],

                            'label': field['label'],

                            'value': parsed['fields'].get(field['key'], ''),

                        }

                        for field in meta['fields']

                    ]

                else:

                    entry.rows = []

                    entry.value = parsed['value']

                entry.sheet_url = sheet_url

                entry.sheet_tab = parsed.get('sheet') or ''

                entry.sheet_synced_at = timezone.now()

                entry.updated_by = request.user

                entry.save()

                return redirect(next_url if next_allowed else 'home')

        return _render_editor()



    if request.method == 'POST' and request.POST.get('action') == 'remove_workbook':

        if entry is None:

            entry = DatasetEntry(office=office, key=dataset_key)

        if entry.workbook:

            entry.workbook.delete(save=False)

        entry.workbook = None

        entry.workbook_name = ''

        entry.value = ''

        entry.rows = []

        entry.note = ''

        entry.updated_by = request.user

        entry.save()

        return redirect(next_url if next_allowed else 'home')



    if request.method == 'POST' and request.POST.get('action') == 'remove_sheet':

        sheet_name = (request.POST.get('sheet_name') or '').strip()

        if not entry or not entry.workbook:

            form = DatasetWorkbookForm(

                initial={'note': entry.note if entry else ''},

                columns=meta.get('columns'),

                fields=meta.get('fields'),

                field_values=field_values,

            )

            form.add_error(None, 'No uploaded workbook to remove a worksheet from.')

        elif not sheet_name:

            form = DatasetWorkbookForm(

                initial={'note': entry.note if entry else ''},

                columns=meta.get('columns'),

                fields=meta.get('fields'),

                field_values=field_values,

            )

            form.add_error(None, 'Select a worksheet to remove.')

        else:

            try:

                from io import BytesIO

                from openpyxl import load_workbook

                with entry.workbook.open('rb') as workbook_file:

                    wb = load_workbook(workbook_file)

                if sheet_name not in wb.sheetnames:

                    raise ValueError('Selected worksheet was not found in the workbook.')

                if len(wb.sheetnames) <= 1:

                    raise ValueError('Cannot remove the last worksheet. Remove the workbook instead.')

                wb.remove(wb[sheet_name])

                buffer = BytesIO()

                wb.save(buffer)

                buffer.seek(0)



                # Re-parse remaining workbook using existing dataset rules.

                parsed_rows = []

                parsed_value = ''

                parsed_fields = {}

                columns = meta.get('columns')

                fields = meta.get('fields')

                if columns:

                    parsed_rows = excel.read_rows(buffer, columns)

                elif fields:

                    parsed_fields = excel.read_fields(buffer, fields, fallback=field_values)

                else:

                    parsed_value = excel.read_value(buffer)

                buffer.seek(0)



                if entry.workbook:

                    entry.workbook.delete(save=False)

                from django.core.files.base import ContentFile

                filename = Path(entry.workbook_name or excel.workbook_filename(office_key, dataset_key)).name

                entry.workbook.save(filename, ContentFile(buffer.read()), save=False)

                entry.workbook_name = filename

                if columns:

                    entry.value = ''

                    entry.rows = parsed_rows

                elif fields:

                    entry.value = ''

                    entry.rows = [

                        {'key': field['key'], 'label': field['label'], 'value': parsed_fields.get(field['key'], '')}

                        for field in fields

                    ]

                else:

                    entry.rows = []

                    entry.value = parsed_value

                entry.updated_by = request.user

                entry.save()

                return redirect(next_url if next_allowed else 'home')

            except Exception as exc:

                form = DatasetWorkbookForm(

                    initial={'note': entry.note if entry else ''},

                    columns=meta.get('columns'),

                    fields=meta.get('fields'),

                    field_values=field_values,

                )

                form.add_error(None, f'Could not remove worksheet: {exc}')

        # fall through to render with form errors

        return _render_editor(form)



    if request.method == 'POST':

        form = DatasetWorkbookForm(

            request.POST,

            request.FILES,

            columns=meta.get('columns'),

            fields=meta.get('fields'),

            field_values=field_values,

        )

        if form.is_valid():

            workbook = form.cleaned_data['workbook']

            if entry is None:

                entry = DatasetEntry(office=office, key=dataset_key)

            if entry.workbook:

                entry.workbook.delete(save=False)

            entry.workbook = workbook

            entry.workbook_name = Path(workbook.name).name

            if meta.get('columns'):

                entry.value = ''

                entry.rows = form.parsed_rows

            elif meta.get('fields'):

                entry.value = ''

                entry.rows = [

                    {

                        'key': field['key'],

                        'label': field['label'],

                        'value': form.parsed_fields.get(field['key'], ''),

                    }

                    for field in meta['fields']

                ]

            else:

                entry.rows = []

                entry.value = form.parsed_value

            entry.note = form.cleaned_data['note']

            entry.sheet_url = ''

            entry.sheet_tab = ''

            entry.sheet_synced_at = None

            entry.updated_by = request.user

            entry.save()

            return redirect(next_url if next_allowed else 'home')

    else:

        form = DatasetWorkbookForm(

            initial={'note': entry.note if entry else ''},

            columns=meta.get('columns'),

            fields=meta.get('fields'),

            field_values=field_values,

        )



    return _render_editor(form)





@login_required

def dataset_workbook(request, office_key, dataset_key):

    """Download the uploaded workbook for one dataset."""

    meta = get_dataset(office_key, dataset_key)

    if meta is None:

        raise Http404('Unknown dataset')



    office = Office.objects.filter(key=office_key).first()

    if office is None:

        raise Http404('Unknown office')



    if not permissions.can_edit_office(request.user, office_key):

        raise PermissionDenied



    entry = DatasetEntry.objects.filter(office=office, key=dataset_key).first()



    if entry is None or not entry.workbook:

        raise Http404('No workbook uploaded')



    filename = (

        Path(entry.workbook_name).name

        if entry.workbook_name

        else excel.workbook_filename(office_key, dataset_key)

    )

    return FileResponse(

        entry.workbook.open('rb'),

        content_type=excel.XLSX_CONTENT_TYPE,

        as_attachment=True,

        filename=filename,

    )





@login_required

def staff_list(request):

    """List staff accounts; administrators only."""

    if not permissions.can_manage_staff(request.user):

        raise PermissionDenied



    staff = (

        StaffProfile.objects.select_related('user')

        .prefetch_related('offices')

        .order_by('user__username')

    )

    return render(request, 'pages/staff_list.html', {'staff': staff})





@login_required

def staff_create(request):

    """Create a staff account and assign its offices; administrators only."""

    if not permissions.can_manage_staff(request.user):

        raise PermissionDenied



    if request.method == 'POST':

        form = StaffCreateForm(request.POST)

        if form.is_valid():

            user = form.save()

            profile = StaffProfile.objects.create(user=user)

            profile.offices.set(form.cleaned_data['offices'])

            return redirect('staff_list')

    else:

        form = StaffCreateForm()



    return render(request, 'pages/staff_form.html', {'form': form})
@login_required
def staff_password_reset(request, user_id):
    """Reset a staff account password; administrators only."""
    if not permissions.can_manage_staff(request.user):
        raise PermissionDenied

    User = get_user_model()
    staff_user = get_object_or_404(User, pk=user_id, staff_profile__isnull=False)

    if request.method == 'POST':
        form = SetPasswordForm(staff_user, request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, f"Password updated for {staff_user.username}.")
            messages.warning(request, "The staff member must use the new password the next time they sign in.")
            return redirect('staff_list')
    else:
        form = SetPasswordForm(staff_user)

    return render(request, 'pages/staff_password_reset.html', {
        'form': form,
        'staff_user': staff_user,
    })
