"""Dataset entry lookups shared by the page views.

A single query builds a ``(office_key, dataset_key)`` map that the views use to
overlay the latest saved values onto the card configuration.
"""

from .models import DatasetEntry


def entry_map():
    """Return ``{(office_key, dataset_key): DatasetEntry}`` for every entry."""
    entries = DatasetEntry.objects.select_related('office').all()
    return {(entry.office.key, entry.key): entry for entry in entries}


def value_for(entries, office_key, dataset_key, default='\u2014'):
    """Return the saved value for a dataset, falling back to ``default``."""
    entry = entries.get((office_key, dataset_key))
    if entry and entry.value:
        return entry.value
    return default


def note_for(entries, office_key, dataset_key):
    """Return the saved note for a dataset, or an empty string."""
    entry = entries.get((office_key, dataset_key))
    return entry.note if entry else ''
