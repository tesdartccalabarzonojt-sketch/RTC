"""Forms for account and dataset editing."""

from io import BytesIO

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from . import excel, sheets
from .models import Office
from .navigation import MODULES

User = get_user_model()

# Workspace modules shown in staff creation. Each module maps to the office
# record(s) that back its editable datasets.
MODULE_OFFICE_CHOICES = [(module['slug'], module['label']) for module in MODULES]
MODULE_OFFICE_KEYS = {
    'utpras': ('utpras',),
    'assessment': ('assessment',),
    'job-linkages': ('job-linkages',),
    'registrar': (
        'monitoring',
        'scholarship',
        'learners',
        'programs',
        'special-clients',
    ),
    'admin': ('admin',),
    'compliance-audit': ('assessment', 'utpras'),
    'rtc-meet': ('rtc-meet',),
}
MODULE_OFFICE_DEFAULTS = {
    module['slug']: {
        'name': module['label'],
        'description': module.get('hint', ''),
    }
    for module in MODULES
}


class DatasetSheetForm(forms.Form):
    """Connects one office dataset to a link-shared Google Sheet."""

    sheet_url = forms.CharField(
        label='Google Sheet link',
        max_length=sheets.MAX_URL_LENGTH,
        widget=forms.URLInput(
            attrs={
                'class': 'editor-sheet__input',
                'placeholder': (
                    'https://docs.google.com/spreadsheets/d/.../edit#gid=0'
                ),
                'autocomplete': 'off',
                'spellcheck': 'false',
            }
        ),
        error_messages={
            'required': 'Paste the Google Sheet link first.',
        },
    )
    sheet_tab = forms.CharField(
        label='Worksheet (optional)',
        required=False,
        max_length=sheets.MAX_TAB_LENGTH,
        widget=forms.TextInput(
            attrs={
                'class': 'editor-sheet__input',
                'placeholder': 'Leave blank to match this dataset automatically',
                'autocomplete': 'off',
                'spellcheck': 'false',
            }
        ),
        help_text=(
            'Use the exact tab name when a spreadsheet has several worksheets '
            'with similar data.'
        ),
    )

    def clean_sheet_url(self):
        value = (self.cleaned_data['sheet_url'] or '').strip()
        try:
            sheets.normalize_url(value)
        except ValueError as error:
            raise forms.ValidationError(str(error)) from None
        return value

    def clean_sheet_tab(self):
        return (self.cleaned_data.get('sheet_tab') or '').strip()


class StaffCreateForm(UserCreationForm):
    """Administrator form for creating a staff account and assigning offices."""

    first_name = forms.CharField(max_length=150, label='First name')
    last_name = forms.CharField(max_length=150, label='Last name')
    email = forms.EmailField(label='Email address')
    offices = forms.MultipleChoiceField(
        choices=MODULE_OFFICE_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        required=True,
        label='Offices',
        help_text='Select the office(s) this staff account can edit.',
    )
    field_order = (
        'username',
        'first_name',
        'last_name',
        'email',
        'offices',
        'password1',
        'password2',
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.order_fields(
            [
                'username',
                'first_name',
                'last_name',
                'email',
                'offices',
                'password1',
                'password2',
            ]
        )

    def clean_offices(self):
        selected = self.cleaned_data['offices']
        office_keys = []
        for module_key in selected:
            office_keys.extend(MODULE_OFFICE_KEYS.get(module_key, ()))
        # Preserve order, remove duplicates.
        seen = set()
        unique_keys = []
        for key in office_keys:
            if key not in seen:
                seen.add(key)
                unique_keys.append(key)

        offices = []
        for key in unique_keys:
            defaults = MODULE_OFFICE_DEFAULTS.get(key)
            if defaults is None:
                # Registrar sub-offices keep their existing registry names.
                from .offices import get_office

                config = get_office(key)
                defaults = {
                    'name': config['name'] if config else key,
                    'description': config.get('description', '') if config else '',
                }
            office, _ = Office.objects.get_or_create(
                key=key,
                defaults=defaults,
            )
            offices.append(office)
        return offices

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class DatasetWorkbookForm(forms.Form):
    """Uploads the Excel workbook that backs one office dataset."""

    workbook = forms.FileField(
        label='Excel workbook',
        help_text=(
            'Download the current workbook, edit it in Excel, then upload the '
            '.xlsx file here.'
        ),
        widget=forms.ClearableFileInput(
            attrs={'accept': '.xlsx', 'class': 'workbook-input'}
        ),
    )
    note = forms.CharField(
        label='Note (optional)',
        required=False,
        widget=forms.Textarea(
            attrs={
                'rows': 3,
                'placeholder': 'Optional context for this update.',
            }
        ),
    )

    def __init__(
        self,
        *args,
        columns=None,
        fields=None,
        field_values=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.columns = columns or []
        self.value_fields = fields or []
        self.field_values = field_values or {}
        self.parsed_value = ''
        self.parsed_rows = []
        self.parsed_fields = {}

    def clean_workbook(self):
        upload = self.cleaned_data['workbook']

        if not upload.name.lower().endswith('.xlsx'):
            raise forms.ValidationError(
                'Upload an Excel workbook saved as .xlsx.'
            )
        if upload.size > 10 * 1024 * 1024:
            raise forms.ValidationError(
                'The workbook must be 10 MB or smaller.'
            )

        try:
            if self.columns:
                self.parsed_rows = excel.read_rows(upload, self.columns)
            elif self.value_fields:
                self.parsed_fields = excel.read_fields(
                    upload,
                    self.value_fields,
                    fallback=self.field_values,
                )
            else:
                self.parsed_value = excel.read_value(upload)
        except ValueError as error:
            raise forms.ValidationError(str(error))
        except Exception:
            raise forms.ValidationError(
                'That file could not be read as an Excel workbook.'
            )
        finally:
            upload.seek(0)

        if (
            not self.columns
            and not self.value_fields
            and len(self.parsed_value) > excel.VALUE_MAX_LENGTH
        ):
            raise forms.ValidationError(
                'The value next to the "Value" label must be '
                f'{excel.VALUE_MAX_LENGTH} characters or fewer.'
            )

        return upload


class MultiDatasetWorkbookForm(forms.Form):
    """Uploads one workbook for several datasets.

    A single workbook may hold one worksheet per dataset. Every accessible
    dataset reads the worksheet whose headers/labels match it; the upload is
    rejected as a whole when one dataset cannot be read.
    """

    workbook = forms.FileField(
        label='Excel workbook',
        widget=forms.ClearableFileInput(
            attrs={'accept': '.xlsx', 'class': 'workbook-input'}
        ),
    )
    note = forms.CharField(
        label='Note (optional)',
        required=False,
        widget=forms.Textarea(
            attrs={
                'rows': 3,
                'placeholder': 'Optional context for this update.',
            }
        ),
    )

    def __init__(self, *args, datasets=None, workbook_help=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.datasets = datasets or []
        self.parsed = {}
        if workbook_help:
            self.fields['workbook'].help_text = workbook_help

    def clean_workbook(self):
        upload = self.cleaned_data['workbook']

        if not upload.name.lower().endswith('.xlsx'):
            raise forms.ValidationError(
                'Upload an Excel workbook saved as .xlsx.'
            )
        if upload.size > 10 * 1024 * 1024:
            raise forms.ValidationError(
                'The workbook must be 10 MB or smaller.'
            )

        data = upload.read()
        for meta in self.datasets:
            buffer = BytesIO(data)
            try:
                if meta.get('columns'):
                    sheet_name = excel.choose_sheet(
                        buffer,
                        meta['columns'],
                        preferred=[
                            meta.get('key', ''),
                            meta.get('label', ''),
                            meta.get('office', ''),
                        ],
                    )
                    buffer.seek(0)
                    rows = excel.read_rows(
                        buffer,
                        meta['columns'],
                        sheet_name=sheet_name or None,
                    )
                    if not rows:
                        raise ValueError(
                            'no data rows were found below its header row.'
                        )
                    self.parsed[(meta['office'], meta['key'])] = {
                        'rows': rows,
                        'sheet': sheet_name,
                    }
                elif meta.get('fields'):
                    buffer.seek(0)
                    rows = excel.read_fields(
                        buffer,
                        meta['fields'],
                        fallback=meta.get('field_values'),
                        sheet_name=None,
                    )
                    self.parsed[(meta['office'], meta['key'])] = {
                        'rows': rows,
                        'sheet': '',
                    }
                else:
                    buffer.seek(0)
                    value = excel.read_value(buffer)
                    if not value:
                        raise ValueError('no readable value was found.')
                    self.parsed[(meta['office'], meta['key'])] = {
                        'value': value,
                        'sheet': '',
                    }
            except ValueError as error:
                raise forms.ValidationError(
                    f'{meta["label"]}: {error}'
                ) from None
            except Exception:
                raise forms.ValidationError(
                    'That file could not be read as an Excel workbook.'
                ) from None

        upload.seek(0)
        return upload


class ComplianceAuditWorkbookForm(MultiDatasetWorkbookForm):
    """Backwards-compatible name for the combined audit workbook form."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault(
            'workbook_help',
            (
                'Add the Assessment and UTPRAS worksheets to one .xlsx file, '
                'then upload it here.'
            ),
        )
        super().__init__(*args, **kwargs)
