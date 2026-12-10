"""Forms for account and dataset editing."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from . import excel
from .models import Office

User = get_user_model()


class StaffCreateForm(UserCreationForm):
    """Administrator form for creating a staff account and assigning offices."""

    first_name = forms.CharField(max_length=150, label='First name')
    last_name = forms.CharField(max_length=150, label='Last name')
    email = forms.EmailField(label='Email address')
    offices = forms.ModelMultipleChoiceField(
        queryset=Office.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=True,
        label='Offices this account may edit',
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
