"""Keep Google Sheet datasets fresh without pressing "Sync now".

A dataset linked to a Google Sheet is re-imported automatically:

* every workspace page imports its linked sheets before the cards are built,
  but only when the saved copy is older than :data:`SYNC_TTL`, so a burst of
  page loads does not hammer Google;
* workspace pages poll :func:`revision` through ``views.sheet_status`` and
  reload themselves when a dataset changed, so an open tab picks up new rows.

Imports are best-effort. A download or parse failure leaves the last good rows
in place, never blanks the workspace, and is retried only after
:data:`RETRY_AFTER`, so a sheet that briefly goes offline does not slow every
page load.
"""

import hashlib
import logging
import threading
from datetime import timedelta
from io import BytesIO

from django.utils import timezone

from . import sheets
from .models import DatasetEntry
from .offices import get_dataset

logger = logging.getLogger(__name__)

#: How often an open workspace asks whether its datasets changed, in ms.
POLL_INTERVAL_MS = 10000

#: A page load re-imports a linked sheet older than this, so refreshing the
#: browser always shows the spreadsheet as it is now.
PAGE_SYNC_TTL = timedelta(seconds=5)

#: The polling endpoint only downloads when the saved copy is this old, so a
#: workspace left open does not ask Google every few seconds.
SYNC_TTL = timedelta(seconds=20)

#: How long a failed import is remembered before the link is tried again.
RETRY_AFTER = timedelta(minutes=5)

_lock = threading.Lock()
_failures = {}


def linked_entries():
    """Return every dataset entry connected to a Google Sheet."""
    return list(
        DatasetEntry.objects.select_related('office').exclude(sheet_url='')
    )


def revision():
    """Return a short fingerprint of every saved dataset.

    Workspace pages embed the fingerprint they were rendered from and compare
    it with a later call: a different value means some dataset changed, so the
    page can reload to show the current rows.
    """
    parts = [
        f'{entry.office.key}/{entry.key}:{entry.updated_at.isoformat()}'
        for entry in DatasetEntry.objects.order_by('id')
    ]
    return hashlib.sha1('|'.join(parts).encode('utf-8')).hexdigest()[:16]


def forget_failures():
    """Clear the failed-import memory (used by tests and manual syncs)."""
    _failures.clear()


def _is_due(entry, now, ttl):
    """Return ``True`` when the entry's saved copy is older than ``ttl``."""
    return (
        entry.sheet_synced_at is None
        or now - entry.sheet_synced_at >= ttl
    )


def _is_cooling_down(url, now):
    """Return ``True`` while a failed import for ``url`` waits to be retried."""
    failed_at = _failures.get(url)
    return failed_at is not None and now - failed_at < RETRY_AFTER


def _field_values(entry):
    """Return the currently saved field values used as a fallback."""
    return {
        row.get('key'): row.get('value', '')
        for row in entry.rows
        if isinstance(row, dict) and row.get('key')
    }


def _apply(entry, meta, parsed, synced_at):
    """Store one parsed dataset, touching ``updated_at`` only on real changes."""
    if meta.get('columns'):
        value, rows = '', parsed['rows']
    elif meta.get('fields'):
        value = ''
        rows = [
            {
                'key': field['key'],
                'label': field['label'],
                'value': parsed['fields'].get(field['key'], ''),
            }
            for field in meta['fields']
        ]
    else:
        value, rows = parsed.get('value', ''), []

    tab = parsed.get('sheet') or ''
    if entry.value == value and entry.rows == rows and entry.sheet_tab == tab:
        # Same content: only record that the sheet was checked, so a polling
        # page does not reload again for an unchanged spreadsheet.
        entry.sheet_synced_at = synced_at
        entry.save(update_fields=('sheet_synced_at',))
        return False

    entry.value = value
    entry.rows = rows
    entry.sheet_tab = tab
    entry.sheet_synced_at = synced_at
    entry.save(
        update_fields=(
            'value',
            'rows',
            'sheet_tab',
            'sheet_synced_at',
            'updated_at',
        )
    )
    return True


def _import(entries, now):
    """Download each linked sheet once and update every dataset using it."""
    groups = {}
    for entry in entries:
        groups.setdefault(entry.sheet_url, []).append(entry)

    imported = 0
    for url, group in groups.items():
        try:
            payload = sheets.fetch_workbook(url).read()
        except Exception as error:  # network, share settings, or bad export
            logger.warning('Google Sheet auto-sync failed for %s: %s', url, error)
            _failures[url] = now
            continue

        _failures.pop(url, None)
        for entry in group:
            meta = get_dataset(entry.office.key, entry.key)
            if meta is None:
                continue
            try:
                parsed = sheets.parse_workbook(
                    meta,
                    BytesIO(payload),
                    field_values=_field_values(entry),
                    sheet_tab=entry.sheet_tab,
                )
            except sheets.WorksheetError as error:
                # The pinned worksheet was renamed or removed. Read whichever
                # worksheet matches the dataset instead of freezing on the
                # last good copy, and record the worksheet that was used.
                logger.warning(
                    'Google Sheet auto-sync: %s/%s is pinned to a missing '
                    'worksheet, reading any matching worksheet instead: %s',
                    entry.office.key,
                    entry.key,
                    error,
                )
                try:
                    parsed = sheets.parse_workbook(
                        meta,
                        BytesIO(payload),
                        field_values=_field_values(entry),
                        sheet_tab='',
                    )
                except Exception as fallback_error:
                    logger.warning(
                        'Google Sheet auto-sync could not read %s/%s: %s',
                        entry.office.key,
                        entry.key,
                        fallback_error,
                    )
                    continue
            except Exception as error:
                logger.warning(
                    'Google Sheet auto-sync could not read %s/%s: %s',
                    entry.office.key,
                    entry.key,
                    error,
                )
                continue
            _apply(entry, meta, parsed, now)
            imported += 1
    return imported


def refresh_linked_sheets(force=False, entries=None, ttl=None):
    """Re-import every linked sheet whose saved copy is stale.

    Returns the number of datasets imported. ``ttl`` overrides the freshness
    window (page loads use :data:`PAGE_SYNC_TTL` so a browser refresh always
    re-checks, while the polling endpoint uses :data:`SYNC_TTL`). ``force``
    bypasses both the window and the failure cool-down and is used by the
    manual "Sync now" action.
    """
    now = timezone.now()
    window = SYNC_TTL if ttl is None else ttl
    linked = entries if entries is not None else linked_entries()
    due = [entry for entry in linked if entry.sheet_url]
    if not force:
        due = [entry for entry in due if _is_due(entry, now, window)]
        due = [entry for entry in due if not _is_cooling_down(entry.sheet_url, now)]
    if not due:
        return 0

    # Another request is already importing; let it finish instead of
    # downloading the same workbook twice.
    if not _lock.acquire(blocking=False):
        return 0
    try:
        return _import(due, now)
    finally:
        _lock.release()
