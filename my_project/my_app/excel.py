"""Excel workbook helpers for dataset editing.

Every dataset is backed by one ``.xlsx`` workbook. Three layouts are
supported:

* value datasets read the cell written next to the ``Value`` label;
* tabular datasets (the monitoring records) read a header row plus one row per
  implementation record;
* field datasets (program status) read a value beside each configured label.

Uploads are parsed with openpyxl. Parsers search every sheet, so a cover or
summary sheet in front of the data does not break an upload.
"""

from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

XLSX_CONTENT_TYPE = (
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
)
VALUE_LABEL = 'Value'
VALUE_MAX_LENGTH = 120
ROW_MAX_LENGTH = 200
ROW_LIMIT = 500
HEADER_SCAN_ROWS = 30
FIELD_VALUE_LOOKAHEAD_ROWS = 5


def stringify(value):
    """Convert a workbook cell value into the compact text a card displays."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'Yes' if value else 'No'
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, (date, datetime)):
        return value.strftime('%Y-%m-%d')
    return str(value).strip()


_IRREGULAR_PLURALS = {
    'fishermen': 'fisherman',
    'people': 'person',
    'children': 'child',
    'men': 'man',
    'women': 'woman',
}


def _singularize(word):
    """Return a simple English singular form of a word for label matching."""
    if word in _IRREGULAR_PLURALS:
        return _IRREGULAR_PLURALS[word]
    if len(word) > 3 and word.endswith('ies'):
        return f'{word[:-3]}y'
    if len(word) > 4 and word.endswith('es') and word[-3] in 'sxzh':
        return word[:-2]
    if len(word) > 3 and word.endswith('s') and not word.endswith('ss'):
        return word[:-1]
    return word


def _normalize_label(value):
    """Normalize a label cell for tolerant matching.

    Case, spacing, punctuation, ``&`` versus ``and``, and simple plural
    endings are ignored, so ``Senior Citizen Beneficiaries`` matches
    ``Senior Citizens Beneficiaries``, ``Farmers & Fishermen`` matches
    ``Farmers and Fishermen``, and ``On-Going Programs`` matches
    ``ON GOING PROGRAMS``.
    """
    words = []
    current = []
    for character in str(value).casefold().replace('&', ' and '):
        if character.isalnum():
            current.append(character)
        elif current:
            words.append(''.join(current))
            current = []
    if current:
        words.append(''.join(current))
    return ''.join(_singularize(word) for word in words)


def sheet_names(source):
    """Return the worksheet titles in a workbook, in workbook order."""
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        return list(workbook.sheetnames)
    finally:
        workbook.close()


def sheet_title(titles, requested):
    """Return the actual worksheet title matching a typed name.

    Matching ignores case, spacing, punctuation, and simple plurals. Returns
    ``''`` when no name was requested and ``None`` when the name is not found.
    """
    value = str(requested or '').strip()
    if not value:
        return ''
    if value in titles:
        return value
    wanted = _normalize_label(value)
    for title in titles:
        if _normalize_label(title) == wanted:
            return title
    return None


def _select_sheets(workbook, sheet_name=None):
    """Return the workbook worksheets, optionally narrowed to one sheet."""
    if not sheet_name:
        return list(workbook.worksheets)

    title = sheet_title(workbook.sheetnames, sheet_name)
    if title is None:
        raise ValueError(
            f'Worksheet "{sheet_name}" was not found. This workbook has: '
            + ', '.join(workbook.sheetnames)
            + '.'
        )
    return [workbook[title]]


def read_value(source, sheet_name=None):
    """Return the card value stored in a workbook.

    Looks for a ``Value`` label in columns A/B of any sheet, then falls back to
    cell ``B3`` of the first sheet and finally to the first number it finds.
    Pass ``sheet_name`` to read one worksheet only.
    """
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        sheets = _select_sheets(workbook, sheet_name)
        for sheet in sheets:
            for row in sheet.iter_rows(min_col=1, max_col=2, values_only=True):
                if len(row) < 2:
                    continue
                label, value = row[0], row[1]
                if (
                    isinstance(label, str)
                    and _normalize_label(label) == _normalize_label(VALUE_LABEL)
                ):
                    return stringify(value)

        sheet = sheets[0]
        for row in sheet.iter_rows(min_row=1, max_row=5, min_col=1, max_col=2):
            for cell in row:
                if cell.coordinate == 'B3' and cell.value not in (None, ''):
                    return stringify(cell.value)

        for row in sheet.iter_rows(values_only=True):
            for cell_value in row:
                if isinstance(cell_value, (int, float)) and not isinstance(
                    cell_value, bool
                ):
                    return stringify(cell_value)
    finally:
        workbook.close()

    return ''


def read_rows(source, columns, sheet_name=None):
    """Return tabular records from a workbook.

    Every sheet is searched for a header row in its first ``HEADER_SCAN_ROWS``
    rows, so a cover or summary sheet in front of the records does not break
    the upload. The columns may appear in any order; each cell is converted to
    the compact text shown on the workspace. Pass ``sheet_name`` to read one
    worksheet only. Raises ``ValueError`` with a user-facing message when no
    sheet has the header or the data is too large.
    """
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        sheets = [
            (sheet.title, list(sheet.iter_rows(values_only=True)))
            for sheet in _select_sheets(workbook, sheet_name)
        ]
    finally:
        workbook.close()

    labels = {}
    for column in columns:
        labels[_normalize_label(column['label'])] = column['key']
        for alias in column.get('aliases', []):
            labels[_normalize_label(alias)] = column['key']
    required = [column for column in columns if column.get('required', True)]
    expected = ', '.join(column['label'] for column in columns)
    best_found = {}
    for _title, rows in sheets:
        for index, row in enumerate(rows[:HEADER_SCAN_ROWS]):
            found = {}
            for cell_index, cell in enumerate(row):
                key = (
                    labels.get(_normalize_label(cell))
                    if cell is not None
                    else None
                )
                if key is not None and key not in found:
                    found[key] = cell_index
            _fill_unlabelled_headers(found, row, rows, index, columns)
            _infer_missing_columns(found, row, rows, index, columns)
            if len(found) > len(best_found):
                best_found = found
            if all(column['key'] in found for column in required):
                return _records_from_sheet(rows, index, found, columns)

    required_columns = required or columns
    if len(required_columns) == 1:
        fallback = _single_column_rows(sheets, required_columns[0])
        if fallback is not None:
            return fallback

    if best_found:
        missing = [
            column['label']
            for column in required_columns
            if column['key'] not in best_found
        ]
        if missing:
            # If the only missing required column is a name-like field, accept
            # the first unmapped text column from the best-matching header row.
            if len(missing) == 1:
                missing_key = next(
                    column['key']
                    for column in required_columns
                    if column['key'] not in best_found
                )
                if missing_key == 'name':
                    repaired = _repair_missing_name_column(
                        sheets, best_found, missing_key
                    )
                    if repaired is not None:
                        index, found = repaired
                        for _title, rows in sheets:
                            if len(rows) > index:
                                return _records_from_sheet(rows, index, found, columns)
            raise ValueError(
                'The workbook is missing these required columns: '
                + ', '.join(missing)
                + f'. Add a header row with: {expected}.'
            )
    raise ValueError(
        'The workbook needs a header row with these columns on one sheet: '
        f'{expected}.'
    )


def choose_sheet(source, columns, preferred=''):
    """Return the worksheet whose header row best matches ``columns``.

    Every worksheet is scored by how many configured columns appear in its
    first ``HEADER_SCAN_ROWS`` rows. A sheet that contains every required
    column always wins over one that is missing a required column. Ties are
    broken by a worksheet whose name matches a preferred hint (for example the
    dataset key/label or office key), then by the number of matched columns.
    ``preferred`` may be a string or a list/tuple of hints. Returns ``''`` when
    no worksheet has a recognizable header row.
    """
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        sheets = [
            (sheet.title, list(sheet.iter_rows(values_only=True)))
            for sheet in workbook.worksheets
            if not _is_reference_sheet(sheet.title)
        ]
    finally:
        workbook.close()

    labels = {}
    for column in columns:
        labels[_normalize_label(column['label'])] = column['key']
        for alias in column.get('aliases', []):
            labels[_normalize_label(alias)] = column['key']
    required = [column for column in columns if column.get('required', True)]

    if isinstance(preferred, (list, tuple)):
        preferences = [str(p or '').strip() for p in preferred if str(p or '').strip()]
    else:
        preferences = [str(preferred or '').strip()] if str(preferred or '').strip() else []
    wanted = [(p, _normalize_label(p)) for p in preferences]

    best_title = ''
    best_score = None
    for title, rows in sheets:
        title_norm = _normalize_label(title)
        title_folded = title.casefold()
        # Strong match when a specific dataset hint (key/label) matches the tab
        # name; weaker when only a generic hint (office key) matches.
        name_match = 0
        for original, normalized in wanted:
            if not normalized:
                continue
            if normalized == title_norm or title_folded.startswith(original.casefold()):
                name_match = max(name_match, 2)
            elif normalized in title_norm or title_norm in normalized:
                name_match = max(name_match, 1)
        for index, row in enumerate(rows[:HEADER_SCAN_ROWS]):
            found = {}
            for cell_index, cell in enumerate(row):
                key = (
                    labels.get(_normalize_label(cell))
                    if cell is not None
                    else None
                )
                if key is not None and key not in found:
                    found[key] = cell_index
            _fill_unlabelled_headers(found, row, rows, index, columns)
            _infer_missing_columns(found, row, rows, index, columns)
            if not found:
                continue
            score = (
                all(column['key'] in found for column in required),
                name_match,
                len(found),
            )
            if best_score is None or score > best_score:
                best_title, best_score = title, score
    return best_title


def _fill_unlabelled_headers(found, row, rows, index, columns):
    """Map blank header cells that sit inside a merged header span.

    Worksheets often merge a header across two columns (for example
    ``RECOGNITION NO. (MCC)`` over the number and its type). Read-only mode
    only exposes the text in the first column, so a blank header cell directly
    after a matched one is treated as the next unmapped configured column when
    the column has data below the header.
    """
    if len(found) == len(columns):
        return
    mapped = set(found.values())
    for cell_index in range(len(row)):
        if cell_index in mapped or cell_index - 1 not in mapped:
            continue
        if row[cell_index] not in (None, ''):
            continue
        below = [
            data_row[cell_index]
            for data_row in rows[index + 1:index + 1 + 10]
            if cell_index < len(data_row) and data_row[cell_index] not in (None, '')
        ]
        if not below:
            continue
        for column in columns:
            if column['key'] not in found:
                found[column['key']] = cell_index
                mapped.add(cell_index)
                break


def _infer_missing_columns(found, row, rows, index, columns):
    """Map obvious unlabeled columns when the header text doesn't match.

    Some sheets leave a data column unlabeled (e.g. a WTR/NTR status column
    beside a registration number). When a required column is still unmapped,
    infer it from the data values in unmapped columns.
    """
    missing = [column for column in columns if column['key'] not in found]
    if not missing:
        return
    mapped = set(found.values())
    for column in missing:
        if column['key'] not in ('status', 'certificate_status'):
            continue
        for cell_index in range(len(row)):
            if cell_index in mapped:
                continue
            sample = []
            for data_row in rows[index + 1:index + 1 + 15]:
                if cell_index >= len(data_row):
                    continue
                value = data_row[cell_index]
                if value in (None, ''):
                    continue
                sample.append(str(value).strip().upper())
            if not sample:
                continue
            allowed = {'WTR', 'NTR', 'CTPR', 'MCC', 'RPL'}
            if all(value in allowed for value in sample):
                found[column['key']] = cell_index
                mapped.add(cell_index)
                break


def _records_from_sheet(rows, header_index, mapping, columns):
    """Return the records below a header row in one sheet."""
    records = []
    for offset, row in enumerate(rows[header_index + 1:], start=1):
        record = {}
        for column in columns:
            cell_index = mapping.get(column['key'])
            if cell_index is None:
                record[column['key']] = ''
                continue
            cell = row[cell_index] if cell_index < len(row) else None
            record[column['key']] = stringify(cell)

        if not any(record.values()):
            continue

        row_number = header_index + offset + 1
        for column in columns:
            value = record[column['key']]
            if len(value) > ROW_MAX_LENGTH:
                raise ValueError(
                    f'{column["label"]} in row {row_number} is too long '
                    f'({ROW_MAX_LENGTH} characters or fewer).'
                )

        records.append(record)
        if len(records) > ROW_LIMIT:
            raise ValueError(
                f'Upload at most {ROW_LIMIT} rows per workbook.'
            )

    return records


def _single_column_rows(sheets, column):
    """Read a single-column dataset from a simple list without a header.

    Accepts either a plain vertical list (values in any one column) or the
    first column of a sheet. This keeps name-only uploads forgiving when the
    user omitted the ``Name`` header.
    """
    label = _normalize_label(column['label'])
    for _title, rows in sheets:
        candidates = {}
        for row in rows:
            for index, cell in enumerate(row):
                text = stringify(cell)
                if not text or _normalize_label(text) == label:
                    continue
                candidates.setdefault(index, []).append(text)
        if not candidates:
            continue
        # Skip numbering columns (``NO. | 1 | 2 | ...``) so a headerless
        # multi-column table is not read as a list of row numbers or counts.
        ranked = [
            index
            for index in candidates
            if not _looks_like_numbers(candidates[index])
        ]
        if not ranked:
            continue
        column_index = min(
            ranked,
            key=lambda index: (-len(candidates[index]), index),
        )
        values = candidates[column_index]
        records = [{column['key']: value} for value in values]
        if len(records) > ROW_LIMIT:
            raise ValueError(f'Upload at most {ROW_LIMIT} rows per workbook.')
        return records
    return None


def _repair_missing_name_column(sheets, best_found, missing_key):
    """Map a missing name column to the best unmatched text column.

    Used when a sheet has recognizable numeric columns (e.g. Enrolled/Graduates)
    but the name column header is labeled differently than expected.
    """
    for _title, rows in sheets:
        for index, row in enumerate(rows[:HEADER_SCAN_ROWS]):
            row_found = {}
            for key, cell_index in best_found.items():
                if cell_index < len(row):
                    row_found[key] = cell_index
            if len(row_found) != len(best_found):
                continue
            used = set(row_found.values())
            width = max(len(row), (max(used) + 1) if used else 0)
            candidates = []
            for cell_index in range(width):
                if cell_index in used:
                    continue
                sample = []
                for data_row in rows[index + 1:index + 1 + 10]:
                    if cell_index < len(data_row) and data_row[cell_index] not in (None, ''):
                        sample.append(data_row[cell_index])
                if not sample:
                    continue
                numeric = sum(1 for value in sample if _looks_like_number(value))
                text = len(sample) - numeric
                if text >= numeric:
                    candidates.append((-text, cell_index))
            if candidates:
                _, chosen = min(candidates)
                row_found[missing_key] = chosen
                return index, row_found
    return None


def _positional_field_values(sheets, fields):
    """Read field values by position when no labels match.

    Supports two simple shapes:
    - one row of values in order (e.g. ``987 | 654``), or
    - a single column of values in order (one per row).
    This is a last resort so a numbers-only upload is not rejected.
    """
    for rows in sheets:
        grid = [list(row) for row in rows]
        for row_index, row in enumerate(grid):
            for col_index, cell in enumerate(row):
                if not _looks_like_number(cell):
                    continue
                # Horizontal sequence to the right.
                horizontal = [cell]
                next_col = col_index + 1
                while next_col < len(row) and _looks_like_number(row[next_col]):
                    horizontal.append(row[next_col])
                    next_col += 1
                if len(horizontal) == len(fields):
                    return {
                        field['key']: stringify(value)
                        for field, value in zip(fields, horizontal)
                    }

                # Vertical sequence downward.
                vertical = [cell]
                next_row = row_index + 1
                while (
                    next_row < len(grid)
                    and col_index < len(grid[next_row])
                    and _looks_like_number(grid[next_row][col_index])
                ):
                    vertical.append(grid[next_row][col_index])
                    next_row += 1
                if len(vertical) == len(fields):
                    return {
                        field['key']: stringify(value)
                        for field, value in zip(fields, vertical)
                    }
    return None


def _looks_like_number(value):
    """Return True for a cell that is clearly a numeric value."""
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, (int, float)):
        return True
    if isinstance(value, str):
        text = value.strip().replace(',', '')
        return bool(text) and text.lstrip('-').isdigit()
    return False


def _looks_like_numbers(values):
    """Return True for a column dominated by numbers (numbering/ID column)."""
    numeric = sum(1 for value in values if _looks_like_number(value))
    return bool(values) and numeric * 2 >= len(values)


def _is_reference_sheet(title):
    """Return True for sheets that document a workbook instead of holding data.

    Generated workbooks include a ``Guide`` sheet that repeats every label
    beside its explanation. Without this guard the explanation would be read
    as the value when the data sheet is still blank.
    """
    name = str(title).casefold()
    return any(
        word in name
        for word in (
            'guide',
            'instruction',
            'legend',
            'readme',
            'reference',
        )
    )


def _field_value(rows, row_index, column_index, labels):
    """Return the value written beside or underneath a field label.

    Workbooks come in two shapes: a two-column table puts the label in one
    column and its value to the right, while hand-made sheets often list the
    labels across one row ("APPROVED PROGRAMS | IMPLEMENTED PROGRAMS") and the
    numbers on the row below. A neighbouring label is never treated as a value.
    """
    row = rows[row_index]
    for candidate in row[column_index + 1:]:
        if candidate in (None, ''):
            continue
        if _label_key(candidate, labels) is not None:
            break
        return stringify(candidate)

    lookahead = rows[row_index + 1:row_index + 1 + FIELD_VALUE_LOOKAHEAD_ROWS]
    for below in lookahead:
        if column_index >= len(below):
            continue
        candidate = below[column_index]
        if candidate in (None, ''):
            continue
        if _label_key(candidate, labels) is not None:
            break
        return stringify(candidate)

    return ''


def _label_key(cell, labels):
    """Return the field key for a label cell, or ``None``.

    An exact normalized match wins. When the cell wraps a label with extra
    notes (``Senior Citizen Beneficiaries (SC)``) the longest configured label
    contained in the cell is used instead.
    """
    if cell is None:
        return None
    normalized = _normalize_label(cell)
    if not normalized:
        return None
    key = labels.get(normalized)
    if key is not None:
        return key
    matches = [
        (len(label), label_key)
        for label, label_key in labels.items()
        if len(label) >= 8 and label in normalized
    ]
    if matches:
        return max(matches)[1]
    return None


def read_fields(source, fields, fallback=None, sheet_name=None):
    """Return labelled values from a workbook.

    Every sheet is searched for each field label. The value is the first
    non-empty cell to the right, or, when the labels are laid out across a row,
    the first non-empty cell underneath the label. A blank value from one sheet
    can still be filled by a later sheet. Reference sheets (Guide, Legend,
    Instructions) are skipped so their explanations are never stored. Pass
    ``sheet_name`` to read one worksheet only.

    ``fallback`` maps a field key to the value already saved for it. When it is
    given, labels that are absent from the workbook keep their saved value
    instead of failing the upload, so a workbook may update only some fields.
    Without ``fallback`` every label is required.
    """
    workbook = load_workbook(source, read_only=True, data_only=True)
    try:
        sheets = [
            list(sheet.iter_rows(values_only=True))
            for sheet in _select_sheets(workbook, sheet_name)
            if not _is_reference_sheet(sheet.title)
        ]
    finally:
        workbook.close()

    labels = {_normalize_label(field['label']): field['key'] for field in fields}
    for field in fields:
        for alias in field.get('aliases', []):
            labels[_normalize_label(alias)] = field['key']
    found = {}
    for rows in sheets:
        for row_index, row in enumerate(rows):
            for column_index, cell in enumerate(row):
                key = _label_key(cell, labels)
                if key is None or found.get(key):
                    continue
                value = _field_value(rows, row_index, column_index, labels)
                if len(value) > ROW_MAX_LENGTH:
                    raise ValueError(
                        f'{field_label(fields, key)} is too long '
                        f'({ROW_MAX_LENGTH} characters or fewer).'
                    )
                if value or key not in found:
                    found[key] = value
        if len(found) == len(fields) and all(found.values()):
            break

    missing = [
        field['label'] for field in fields if field['key'] not in found
    ]
    if not missing:
        return found

    if not found:
        positional = _positional_field_values(sheets, fields)
        if positional is not None:
            return positional
        raise ValueError(
            'None of the expected labels were found in the workbook: '
            + ', '.join(field['label'] for field in fields)
            + '. Put each label in its own cell with the value beside it.'
        )

    if fallback is None:
        raise ValueError(
            'The workbook needs these labels: '
            + ', '.join(missing)
            + '. Capitals, spacing, and punctuation are ignored, so '
            'ON GOING PROGRAMS also matches On-Going Programs.'
        )

    merged = {field['key']: fallback.get(field['key'], '') for field in fields}
    merged.update(found)
    return merged


def field_label(fields, key):
    """Return the display label for a field key."""
    for field in fields:
        if field['key'] == key:
            return field['label']
    return key


def workbook_filename(office_key, dataset_key):
    """Return a safe download name for a dataset workbook."""
    stem = f'{office_key}-{dataset_key}'
    safe = ''.join(
        character if character.isalnum() or character in '._-' else '-'
        for character in stem
    )
    return f'{safe}.xlsx'


def upload_path(instance, filename):
    """Store one stable workbook per office/dataset pair."""
    suffix = Path(filename).suffix.lower() or '.xlsx'
    return f'datasets/{instance.office.key}/{instance.key}{suffix}'
