"""Connect an office dataset to a Google Sheet.

Every dataset can be linked to one Google Sheet instead of (or in addition to)
an uploaded workbook. The sheet must be readable without Google credentials:
either the link is shared as "Anyone with the link" (Viewer) or the sheet is
published to the web. The link is normalized to Google's workbook export
endpoint, downloaded, and parsed with the same rules as an uploaded ``.xlsx``
workbook, so the workspace cards, tables, and totals update exactly as they do
after an upload.

A spreadsheet may hold several worksheets. The whole workbook is downloaded, so
every dataset reads the tab whose headers or labels match it; an optional
worksheet name pins a dataset to one tab.

No Google API key, OAuth client, or service account is required.
"""

import csv
import re
import time
from io import BytesIO, StringIO
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, parse_qsl, urlencode, urlparse, urlunparse
from urllib.request import Request, urlopen

from openpyxl import Workbook

from . import excel

GOOGLE_HOST = 'docs.google.com'
FETCH_TIMEOUT = 15
MAX_BYTES = 10 * 1024 * 1024
MAX_URL_LENGTH = 500
MAX_TAB_LENGTH = 120

_SPREADSHEET_PATH = re.compile(
    r'^/spreadsheets/d/(?:(?P<published>e)/)?(?P<id>[A-Za-z0-9_-]+)'
)

_SHARE_ERROR = (
    'That Google Sheet could not be read. In Google Sheets choose Share → '
    'Anyone with the link (Viewer), or File → Share → Publish to web, then '
    'paste that link again.'
)


class WorksheetError(ValueError):
    """Raised when a requested worksheet is not in the spreadsheet."""


def sheet_gid(parsed):
    """Return the sheet tab id from the query string or URL fragment."""
    for source in (parsed.query, parsed.fragment):
        values = parse_qs(source or '').get('gid')
        if values:
            gid = str(values[0]).strip()
            if gid:
                return gid
    return ''


def is_csv_link(parsed):
    """Return True for links that already point at a CSV export endpoint."""
    query = (parsed.query or '').casefold()
    return (
        'output=csv' in query
        or 'format=csv' in query
        or 'tqx=out' in query
    )


def _parse_link(raw):
    """Validate a pasted link and return its parsed parts."""
    value = str(raw or '').strip()
    if not value:
        raise ValueError('Paste the Google Sheet link first.')
    if len(value) > MAX_URL_LENGTH:
        raise ValueError('That Google Sheet link is too long.')

    parsed = urlparse(value)
    if parsed.scheme not in ('http', 'https'):
        raise ValueError(
            'Paste the full Google Sheets link, starting with https://.'
        )

    host = (parsed.hostname or '').casefold()
    if host != GOOGLE_HOST:
        raise ValueError(
            'Use a Google Sheets link from docs.google.com. Other links are not '
            'supported.'
        )

    match = _SPREADSHEET_PATH.match(parsed.path or '')
    if not match:
        raise ValueError(
            'That link does not point to a Google Sheet. Open the sheet, copy '
            'its browser address, and paste it here.'
        )
    return value, parsed, match


def normalize_url(raw):
    """Return Google's full-workbook export URL for a pasted Sheets link.

    Accepts edit links (``/spreadsheets/d/<id>/edit#gid=0``), published links
    (``/spreadsheets/d/e/<id>/pubhtml``), and existing CSV export links. The
    workbook export keeps every worksheet, so one spreadsheet can feed several
    datasets from different tabs. Raises ``ValueError`` with a user-facing
    message for anything else.
    """
    value, parsed, match = _parse_link(raw)
    if is_csv_link(parsed):
        return value

    sheet_id = match.group('id')
    if match.group('published'):
        return (
            f'https://{GOOGLE_HOST}/spreadsheets/d/e/{sheet_id}'
            '/pub?output=xlsx'
        )
    return (
        f'https://{GOOGLE_HOST}/spreadsheets/d/{sheet_id}/export?format=xlsx'
    )


def csv_url(raw):
    """Return Google's CSV export URL for one worksheet.

    Used as a fallback when a published spreadsheet refuses the workbook
    export. The ``gid`` in the pasted link selects the worksheet when present.
    """
    value, parsed, match = _parse_link(raw)
    if is_csv_link(parsed):
        return value

    sheet_id = match.group('id')
    gid = sheet_gid(parsed)
    if match.group('published'):
        base = f'https://{GOOGLE_HOST}/spreadsheets/d/e/{sheet_id}/pub?output=csv'
    else:
        base = (
            f'https://{GOOGLE_HOST}/spreadsheets/d/{sheet_id}/export?format=csv'
        )
    return f'{base}&gid={gid}' if gid else base


def _looks_like_html(content_type, data):
    """Return True when Google returned a sign-in or error page instead of data."""
    if content_type in ('text/html', 'application/xhtml+xml'):
        return True
    head = data[:512].lstrip().lower()
    return head.startswith(b'<!doctype html') or head.startswith(b'<html')


def _is_workbook(data):
    """Return True for an .xlsx payload (a ZIP archive)."""
    return data[:4] == b'PK\x03\x04'


def _is_csv(content_type, data):
    """Return True for a CSV payload rather than an HTML page."""
    if 'csv' not in content_type and content_type not in ('text/plain', ''):
        return False
    return not _looks_like_html(content_type, data)


def _fresh_url(url):
    """Add a one-off parameter so Google serves the current workbook.

    Google caches its ``export``/``pub`` responses, so re-syncing a link right
    after an edit could download the rows from before that edit. A unique query
    value per download bypasses the cached copy.
    """
    parsed = urlparse(url)
    query = parse_qsl(parsed.query, keep_blank_values=True)
    query.append(('_fresh', str(time.time_ns())))
    return urlunparse(parsed._replace(query=urlencode(query)))


def _download(url):
    """Fetch a Google URL, enforcing the host, size cap, and friendly errors."""
    request = Request(
        _fresh_url(url),
        headers={
            'User-Agent': 'RTC-Workspace/1.0 (Google Sheets sync)',
            'Cache-Control': 'no-cache, no-store',
            'Pragma': 'no-cache',
        },
    )

    try:
        with urlopen(request, timeout=FETCH_TIMEOUT) as response:
            final_host = (urlparse(response.geturl()).hostname or '').casefold()
            if final_host != GOOGLE_HOST and not final_host.endswith(
                '.googleusercontent.com'
            ):
                raise ValueError(_SHARE_ERROR)
            content_type = (
                response.headers.get('Content-Type') or ''
            ).split(';')[0].strip().casefold()
            data = response.read(MAX_BYTES + 1)
    except HTTPError:
        raise ValueError(_SHARE_ERROR) from None
    except (URLError, TimeoutError, OSError):
        raise ValueError(
            'Google Sheets could not be reached. Check the connection and the '
            'link, then try again.'
        ) from None

    if len(data) > MAX_BYTES:
        raise ValueError('The Google Sheet is larger than 10 MB.')
    return data, content_type


def workbook_from_csv(text):
    """Build an in-memory workbook from CSV text for the Excel parsers."""
    workbook = Workbook()
    sheet = workbook.active
    for row in csv.reader(StringIO(text)):
        sheet.append([cell if cell != '' else None for cell in row])

    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    buffer.seek(0)
    return buffer


def fetch_workbook(raw_url):
    """Download a shared Google Sheet as an in-memory .xlsx workbook.

    Only ``docs.google.com`` links are fetched, responses are capped at 10 MB,
    and HTML responses (private sheets, deleted files) become a friendly
    ``ValueError`` instead of a parse error. CSV export links are accepted and
    converted to a one-sheet workbook.
    """
    url = normalize_url(raw_url)
    data, content_type = _download(url)

    if _is_workbook(data):
        return BytesIO(data)
    if _is_csv(content_type, data):
        return workbook_from_csv(data.decode('utf-8-sig', errors='replace'))

    # Some published spreadsheets only offer the CSV export. Retry once with
    # that endpoint, keeping the gid from the pasted link when it has one.
    fallback = csv_url(raw_url)
    if fallback != url:
        data, content_type = _download(fallback)
        if _is_workbook(data):
            return BytesIO(data)
        if _is_csv(content_type, data):
            return workbook_from_csv(
                data.decode('utf-8-sig', errors='replace')
            )

    raise ValueError(_SHARE_ERROR)


def parse_dataset(meta, raw_url, field_values=None, sheet_tab=''):
    """Read one dataset's values from a Google Sheet link.

    Returns ``{'rows': [...]}`` for tabular datasets, ``{'fields': {...}}`` for
    label/value datasets, or ``{'value': '...'}`` for single-value datasets.
    The result also carries the chosen worksheet (``sheet``) and every
    worksheet name (``sheets``).
    """
    return parse_workbook(
        meta,
        fetch_workbook(raw_url),
        field_values=field_values,
        sheet_tab=sheet_tab,
    )


def parse_workbook(meta, buffer, field_values=None, sheet_tab=''):
    """Read one dataset from an already-downloaded workbook.

    ``parse_dataset`` uses this after fetching a link. The combined Compliance
    Audit editor downloads one Google Sheet once and reads both the Assessment
    and UTPRAS datasets from it, so each dataset can pick its own worksheet
    without a second request. Pass a fresh or rewound buffer per call.
    """
    buffer.seek(0)
    names = excel.sheet_names(buffer)
    if not names:
        raise ValueError('That Google Sheet is empty. Add data and sync again.')

    chosen = ''
    if sheet_tab:
        chosen = excel.sheet_title(names, sheet_tab)
        if chosen is None:
            raise WorksheetError(
                f'Worksheet "{sheet_tab}" was not found. This spreadsheet has '
                'these worksheets: ' + ', '.join(names) + '.'
            )
    elif meta.get('columns'):
        buffer.seek(0)
        chosen = excel.choose_sheet(
            buffer,
            meta['columns'],
            preferred=[
                meta.get('key', ''),
                meta.get('label', ''),
                meta.get('office', ''),
            ],
        )
    else:
        # A one-value dataset is usually kept on the office's own tab, so
        # prefer that tab when several worksheets exist.
        wanted = str(meta.get('office', '')).strip().casefold()
        if wanted:
            chosen = next(
                (
                    name
                    for name in names
                    if wanted in str(name).casefold()
                ),
                '',
            )

    buffer.seek(0)
    if meta.get('columns'):
        rows = excel.read_rows(
            buffer,
            meta['columns'],
            sheet_name=chosen or None,
        )
        if not rows:
            raise ValueError(
                'The Google Sheet has no data rows below its header row.'
            )
        return {'rows': rows, 'sheet': chosen, 'sheets': names}

    if meta.get('fields'):
        return {
            'fields': excel.read_fields(
                buffer,
                meta['fields'],
                fallback=field_values,
                sheet_name=chosen or None,
            ),
            'sheet': chosen,
            'sheets': names,
        }

    value = excel.read_value(buffer, sheet_name=chosen or None)
    if not value and chosen:
        # The office tab held no readable value; fall back to every tab.
        buffer.seek(0)
        value = excel.read_value(buffer)
        if value:
            chosen = ''
    if not value:
        raise ValueError(
            'The Google Sheet does not contain a readable value. Put the value '
            'beside a "Value" label, in cell B3, or as the first number.'
        )
    if len(value) > excel.VALUE_MAX_LENGTH:
        raise ValueError(
            'The value in the Google Sheet must be '
            f'{excel.VALUE_MAX_LENGTH} characters or fewer.'
        )
    return {'value': value, 'sheet': chosen, 'sheets': names}
