import tempfile
from datetime import date
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from openpyxl import Workbook, load_workbook

from .excel import XLSX_CONTENT_TYPE
from .models import DatasetEntry, Office, StaffProfile

User = get_user_model()

HEADERS = [
    'No. of Slots',
    'Indicative Date',
    'Date of Implementation',
    'Trainer',
    'Status',
]

SAMPLE_ROWS = [
    (25, date(2026, 1, 15), date(2026, 2, 1), 'Maria Santos', 'On-Going'),
    (30, date(2026, 3, 2), None, 'Jose Cruz', 'Planned'),
]


def make_workbook(value='128', label='Value', filename='dataset.xlsx'):
    """Return an uploaded .xlsx with the card value in B3."""
    workbook = Workbook()
    sheet = workbook.active
    sheet['A3'] = label
    sheet['B3'] = value
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    return SimpleUploadedFile(
        filename,
        buffer.getvalue(),
        content_type=XLSX_CONTENT_TYPE,
    )


def make_table_workbook(
    rows=None,
    headers=None,
    filename='monitoring.xlsx',
):
    """Return an uploaded .xlsx with implementation columns and rows."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Implementation'
    sheet.append(headers or HEADERS)
    for row in SAMPLE_ROWS if rows is None else rows:
        sheet.append(list(row))
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    return SimpleUploadedFile(
        filename,
        buffer.getvalue(),
        content_type=XLSX_CONTENT_TYPE,
    )


def make_fields_workbook(
    values=None,
    filename='program-status.xlsx',
    summary_sheet=False,
):
    """Return an uploaded .xlsx with a value beside each program label."""
    values = values or {
        'Approved Programs': '112',
        'Implemented Programs': '88',
        'On-Going Programs': '55',
    }
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Program status'
    if summary_sheet:
        summary = workbook.create_sheet('Summary', 0)
        summary.append(['Programs report'])
        summary.append(['Prepared by', 'RTC Calabarzon'])
    sheet.append(['Program', 'Value'])
    for label, value in values.items():
        sheet.append([label, value])
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    return SimpleUploadedFile(
        filename,
        buffer.getvalue(),
        content_type=XLSX_CONTENT_TYPE,
    )


def make_multisheet_table_workbook(filename='monitoring.xlsx'):
    """Return an upload whose record sheet sits behind a summary sheet."""
    workbook = Workbook()
    summary = workbook.active
    summary.title = 'Summary'
    summary.append(['Monitoring of Training Implementation'])
    summary.append(['Prepared by', 'RTC Calabarzon'])
    sheet = workbook.create_sheet('Implementation')
    sheet.append(HEADERS)
    for row in SAMPLE_ROWS:
        sheet.append(list(row))
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    return SimpleUploadedFile(
        filename,
        buffer.getvalue(),
        content_type=XLSX_CONTENT_TYPE,
    )


def make_deep_header_workbook(filename='monitoring.xlsx'):
    """Return an upload whose header row sits below the top of the sheet."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = 'Implementation'
    sheet.append(['Monitoring of Training Implementation'])
    sheet.append(['Prepared by', 'RTC Calabarzon'])
    for _ in range(12):
        sheet.append([])
    sheet.append(HEADERS)
    for row in SAMPLE_ROWS:
        sheet.append(list(row))
    buffer = BytesIO()
    workbook.save(buffer)
    workbook.close()
    return SimpleUploadedFile(
        filename,
        buffer.getvalue(),
        content_type=XLSX_CONTENT_TYPE,
    )


class AccountAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='Rtc-Admin-Pass-2026',
        )

        cls.staff = User.objects.create_user(
            username='monitor',
            password='Rtc-Staff-Pass-2026',
            first_name='Mara',
            last_name='Ocampo',
            email='monitor@example.com',
        )
        cls.profile = StaffProfile.objects.create(user=cls.staff)
        cls.profile.offices.set([Office.objects.get(key='monitoring')])

        cls.unassigned = User.objects.create_user(
            username='visitor',
            password='Rtc-Visitor-Pass-2026',
        )

    def test_anonymous_topbar_offers_login(self):
        response = self.client.get(reverse('home'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Log in')
        self.assertNotContains(response, 'data-account-menu')

    def test_login_page_renders(self):
        response = self.client.get(reverse('login'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Log in to the workspace')
        self.assertContains(response, 'js/pages/account/main.js')
        self.assertContains(response, 'type="password"')

    def test_login_redirects_to_next_page(self):
        response = self.client.post(
            reverse('login'),
            {
                'username': 'monitor',
                'password': 'Rtc-Staff-Pass-2026',
                'next': reverse('registrar'),
            },
        )

        self.assertRedirects(response, reverse('registrar'))

    def test_workspace_page_is_labelled_programs(self):
        response = self.client.get(reverse('registrar'))

        self.assertContains(response, 'Programs | TESDA Regional Training Center')
        self.assertContains(response, 'aria-label="Programs reports"')
        self.assertContains(response, 'Programs navigation')
        self.assertNotContains(response, 'Registrar')

    def test_dashboard_tile_reads_registrar(self):
        response = self.client.get(reverse('home'))

        self.assertContains(response, 'REGISTRAR')
        self.assertNotContains(response, 'PROGRAMS')

    def test_staff_topbar_shows_role_and_office(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        response = self.client.get(reverse('home'))

        self.assertContains(response, 'data-account-menu')
        self.assertContains(response, 'Staff')
        self.assertContains(response, 'Monitoring')

    def test_anonymous_workspaces_show_read_only_notice(self):
        for name in ('registrar', 'special_clients', 'compliance_audit'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, 'Read-only preview')
                self.assertNotContains(response, 'intro-split--solo')

    def test_signed_in_workspaces_hide_read_only_notice(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        for name in ('registrar', 'special_clients', 'compliance_audit'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertNotContains(response, 'Read-only preview')
                self.assertNotContains(response, 'Workspace access')
                self.assertContains(response, 'intro-split--solo')

    def test_administrator_topbar_links_staff_management(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')
        response = self.client.get(reverse('home'))

        self.assertContains(response, 'Administrator')
        self.assertContains(response, '/accounts/staff/')

    def test_workspace_badge_reports_preview_for_anonymous(self):
        for name in ('registrar', 'special_clients', 'compliance_audit'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, 'Preview mode')
                self.assertNotContains(response, 'Full access')
                self.assertNotContains(response, 'Office access')

    def test_workspace_badge_reports_office_access_for_staff(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        for name in ('registrar', 'special_clients', 'compliance_audit'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, 'Office access')
                self.assertContains(response, 'Editable offices: Monitoring')
                self.assertNotContains(response, 'Full access')
                self.assertNotContains(response, 'Preview mode')

    def test_workspace_badge_reports_no_office_for_unassigned_account(self):
        self.client.login(username='visitor', password='Rtc-Visitor-Pass-2026')
        response = self.client.get(reverse('registrar'))

        self.assertContains(response, 'No office access')
        self.assertNotContains(response, 'Preview mode')

    def test_workspace_badge_reports_full_access_for_administrator(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        for name in ('registrar', 'special_clients', 'compliance_audit'):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertContains(response, 'Full access')
                self.assertNotContains(response, 'Preview mode')
                self.assertNotContains(response, 'Office access')

    def test_anonymous_sees_general_monitoring_preview(self):
        DatasetEntry.objects.create(
            office=Office.objects.get(key='monitoring'),
            key='monitoring',
            rows=[
                {
                    'slots': '25',
                    'indicative_date': '2026-01-15',
                    'implementation_date': '2026-02-01',
                    'trainer': 'Maria Santos',
                    'status': 'On-Going',
                }
            ],
            note='Sensitive implementation detail',
        )

        response = self.client.get(reverse('registrar'))

        self.assertContains(response, '25')
        self.assertContains(response, 'Maria Santos')
        self.assertNotContains(response, 'General preview')
        self.assertNotContains(response, 'Sensitive implementation detail')
        self.assertNotContains(
            response,
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
        )

    def test_unassigned_account_sees_general_monitoring_preview(self):
        self.client.login(username='visitor', password='Rtc-Visitor-Pass-2026')

        response = self.client.get(reverse('registrar'))

        self.assertNotContains(response, 'General preview')
        self.assertContains(response, 'No office access')
        self.assertNotContains(
            response,
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
        )

    def test_monitoring_editor_gets_edit_strip_not_preview(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.get(reverse('registrar'))

        # The monitoring editor sees an edit strip for monitoring; program-status
        # preview may still appear for users without Programs office access.
        self.assertNotContains(response, 'Implementation schedule preview')
        self.assertContains(
            response,
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
        )

    def test_monitoring_panel_lists_implementation_columns(self):
        DatasetEntry.objects.create(
            office=Office.objects.get(key='monitoring'),
            key='monitoring',
            rows=[
                {
                    'slots': '25',
                    'indicative_date': '2026-01-15',
                    'implementation_date': '2026-02-01',
                    'trainer': 'Maria Santos',
                    'status': 'On-Going',
                }
            ],
        )

        response = self.client.get(reverse('registrar'))

        for label in (
            'No. of Slots',
            'Indicative Date',
            'Date of Implementation',
            'Trainer',
            'Status',
        ):
            self.assertContains(response, label)
        self.assertContains(response, 'Maria Santos')
        self.assertContains(response, 'On-Going')

    def test_monitoring_editor_sees_records_and_note(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        DatasetEntry.objects.create(
            office=Office.objects.get(key='monitoring'),
            key='monitoring',
            rows=[
                {
                    'slots': '25',
                    'indicative_date': '2026-01-15',
                    'implementation_date': '2026-02-01',
                    'trainer': 'Maria Santos',
                    'status': 'On-Going',
                }
            ],
            note='Q4 implementation schedule',
        )

        response = self.client.get(reverse('registrar'))

        self.assertContains(response, 'Maria Santos')
        self.assertContains(response, 'Q4 implementation schedule')


class StaffManagementTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='Rtc-Admin-Pass-2026',
        )
        cls.staff = User.objects.create_user(
            username='monitor',
            password='Rtc-Staff-Pass-2026',
        )
        StaffProfile.objects.create(user=cls.staff)

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get(reverse('staff_list'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_staff_cannot_manage_staff(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        self.assertEqual(self.client.get(reverse('staff_list')).status_code, 403)
        self.assertEqual(self.client.get(reverse('staff_create')).status_code, 403)

    def test_administrator_can_list_staff(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')
        response = self.client.get(reverse('staff_list'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'monitor')

    def test_administrator_creates_staff_with_offices(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')
        offices = Office.objects.filter(key__in=['monitoring', 'utpras'])

        response = self.client.post(
            reverse('staff_create'),
            {
                'username': 'newstaff',
                'first_name': 'New',
                'last_name': 'Staff',
                'email': 'new@example.com',
                'offices': [office.pk for office in offices],
                'password1': 'Rtc-New-Staff-2026',
                'password2': 'Rtc-New-Staff-2026',
            },
        )

        self.assertRedirects(response, reverse('staff_list'))

        user = User.objects.get(username='newstaff')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

        keys = set(
            user.staff_profile.offices.values_list('key', flat=True)
        )
        self.assertEqual(keys, {'monitoring', 'utpras'})


class DatasetEditPermissionTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.TemporaryDirectory()
        cls._override = override_settings(MEDIA_ROOT=cls._media.name)
        cls._override.enable()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        cls._override.disable()
        cls._media.cleanup()

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='Rtc-Admin-Pass-2026',
        )
        cls.staff = User.objects.create_user(
            username='monitor',
            password='Rtc-Staff-Pass-2026',
        )
        profile = StaffProfile.objects.create(user=cls.staff)
        profile.offices.set([Office.objects.get(key='monitoring')])

    def setUp(self):
        # Uploaded files are not rolled back with the test transaction, so
        # each test starts from an empty workbook folder.
        for path in Path(self._media.name).rglob('*'):
            if path.is_file():
                path.unlink()

    def test_anonymous_edit_redirects_to_login(self):
        response = self.client.get(
            reverse('dataset_edit', args=['monitoring', 'monitoring'])
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_anonymous_workbook_download_redirects_to_login(self):
        response = self.client.get(
            reverse('dataset_workbook', args=['monitoring', 'monitoring'])
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_staff_can_upload_workbook_for_assigned_office(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        edit_url = reverse('dataset_edit', args=['monitoring', 'monitoring'])

        response = self.client.get(edit_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Download template')
        self.assertContains(response, 'No. of Slots')

        response = self.client.post(
            edit_url,
            {
                'workbook': make_table_workbook(filename='monitoring.xlsx'),
                'note': 'Q4 implementation schedule',
            },
        )
        self.assertEqual(response.status_code, 302)

        entry = DatasetEntry.objects.get(
            office__key='monitoring',
            key='monitoring',
        )
        self.assertEqual(entry.value, '')
        self.assertEqual(entry.workbook_name, 'monitoring.xlsx')
        self.assertEqual(entry.updated_by, self.staff)
        self.assertEqual(len(entry.rows), 2)
        self.assertEqual(entry.rows[0]['slots'], '25')
        self.assertEqual(entry.rows[0]['trainer'], 'Maria Santos')
        self.assertEqual(entry.rows[0]['status'], 'On-Going')
        self.assertTrue(entry.workbook)
        self.assertTrue(entry.workbook.storage.exists(entry.workbook.name))

    def test_upload_finds_header_on_a_later_sheet(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {'workbook': make_multisheet_table_workbook()},
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='monitoring')
        self.assertEqual(len(entry.rows), 2)
        self.assertEqual(entry.rows[0]['slots'], '25')
        self.assertEqual(entry.rows[0]['trainer'], 'Maria Santos')

    def test_upload_finds_header_below_the_first_rows(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {'workbook': make_deep_header_workbook()},
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='monitoring')
        self.assertEqual(len(entry.rows), 2)

    def test_upload_ignores_punctuation_in_column_labels(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {
                'workbook': make_table_workbook(
                    headers=[
                        'NO OF SLOTS',
                        'INDICATIVE DATE',
                        'DATE OF IMPLEMENTATION',
                        'TRAINER',
                        'STATUS',
                    ],
                )
            },
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='monitoring')
        self.assertEqual(len(entry.rows), 2)
        self.assertEqual(entry.rows[0]['slots'], '25')

    def test_upload_reports_the_missing_columns(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {
                'workbook': make_table_workbook(
                    headers=[
                        'No. of Slots',
                        'Indicative Date',
                        'Date of Implementation',
                        'Trainer',
                        'Remarks',
                    ],
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            'The workbook is missing these required columns: Status.',
        )
        self.assertFalse(
            DatasetEntry.objects.filter(office__key='monitoring').exists()
        )

    def test_workbook_download_returns_template_before_upload(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.get(
            reverse('dataset_workbook', args=['monitoring', 'monitoring'])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], XLSX_CONTENT_TYPE)
        self.assertIn(
            'monitoring-monitoring-template.xlsx',
            response['Content-Disposition'],
        )
        self.assertEqual(b''.join(response.streaming_content)[:2], b'PK')

    def test_workbook_download_returns_uploaded_file(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        upload = make_table_workbook(filename='monitoring.xlsx')
        payload = upload.read()
        upload.seek(0)

        self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {'workbook': upload},
        )

        response = self.client.get(
            reverse('dataset_workbook', args=['monitoring', 'monitoring'])
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('monitoring.xlsx', response['Content-Disposition'])
        self.assertEqual(b''.join(response.streaming_content), payload)

    def test_staff_cannot_download_unassigned_workbook(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.get(
            reverse('dataset_workbook', args=['utpras', 'count'])
        )
        self.assertEqual(response.status_code, 403)

    def test_invalid_workbook_is_rejected(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {
                'workbook': SimpleUploadedFile(
                    'broken.xlsx',
                    b'not-a-workbook',
                    content_type=XLSX_CONTENT_TYPE,
                ),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'could not be read as an Excel workbook')
        self.assertFalse(
            DatasetEntry.objects.filter(
                office__key='monitoring',
                key='monitoring',
            ).exists()
        )

    def test_non_xlsx_upload_is_rejected(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {
                'workbook': SimpleUploadedFile(
                    'data.csv',
                    b'value,128',
                    content_type='text/csv',
                ),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'saved as .xlsx')
        self.assertFalse(DatasetEntry.objects.filter(key='monitoring').exists())

    def test_staff_cannot_edit_unassigned_office(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        edit_url = reverse('dataset_edit', args=['utpras', 'count'])

        self.assertEqual(self.client.get(edit_url).status_code, 403)

        response = self.client.post(
            edit_url,
            {'workbook': make_workbook('999', filename='count.xlsx')},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(DatasetEntry.objects.filter(key='count').exists())

    def test_administrator_can_edit_every_office(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        for office_key, dataset_key in [
            ('monitoring', 'monitoring'),
            ('utpras', 'count'),
            ('special-clients', 'client_groups'),
        ]:
            with self.subTest(office=office_key):
                response = self.client.get(
                    reverse('dataset_edit', args=[office_key, dataset_key])
                )
                self.assertEqual(response.status_code, 200)

                response = self.client.get(
                    reverse(
                        'dataset_workbook',
                        args=[office_key, dataset_key],
                    )
                )
                self.assertEqual(response.status_code, 200)

    def test_unknown_dataset_returns_404(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.get(
            reverse('dataset_edit', args=['monitoring', 'nope'])
        )
        self.assertEqual(response.status_code, 404)

    def test_staff_only_sees_edit_actions_for_assigned_office(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        response = self.client.get(reverse('registrar'))

        self.assertContains(
            response,
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
        )
        self.assertNotContains(
            response,
            reverse('dataset_edit', args=['scholarship', 'slots']),
        )

    def test_edit_page_reports_saved_audit_trail(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        edit_url = reverse('dataset_edit', args=['monitoring', 'monitoring'])

        response = self.client.get(edit_url)
        self.assertContains(response, 'has not been updated yet')

        self.client.post(
            edit_url,
            {'workbook': make_table_workbook(filename='monitoring.xlsx')},
        )
        response = self.client.get(edit_url)
        self.assertContains(response, 'Last updated by monitor')

    def test_saved_rows_render_on_workspace_card(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {
                'workbook': make_table_workbook(filename='monitoring.xlsx'),
                'note': 'Q4 implementation schedule',
            },
        )

        response = self.client.get(reverse('registrar'))

        self.assertContains(response, '25')
        self.assertContains(response, 'Maria Santos')
        self.assertContains(response, 'On-Going')
        self.assertContains(response, 'Q4 implementation schedule')

    def test_workspace_previews_five_rows_with_a_full_records_dialog(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        rows = [
            (
                20 + index,
                date(2026, 1, 1),
                date(2026, 2, 1),
                f'Trainer {index}',
                'Completed',
            )
            for index in range(7)
        ]
        self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {'workbook': make_table_workbook(rows=rows)},
        )

        response = self.client.get(reverse('registrar'))
        content = response.content.decode()

        self.assertContains(response, 'Showing 5 of 7 records')
        self.assertContains(response, 'View all records')
        self.assertContains(response, 'data-monitor-dialog="monitoring"')
        self.assertEqual(content.count('Trainer 0'), 2)
        self.assertEqual(content.count('Trainer 4'), 2)
        self.assertEqual(content.count('Trainer 5'), 1)
        self.assertEqual(content.count('Trainer 6'), 1)

    def test_uploaded_workbook_replaces_previous_file(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        edit_url = reverse('dataset_edit', args=['monitoring', 'monitoring'])

        self.client.post(
            edit_url,
            {'workbook': make_table_workbook(filename='first.xlsx')},
        )
        self.client.post(
            edit_url,
            {
                'workbook': make_table_workbook(
                    rows=[
                        (
                            40,
                            date(2026, 5, 4),
                            date(2026, 6, 1),
                            'Ana Reyes',
                            'Completed',
                        )
                    ],
                    filename='second.xlsx',
                )
            },
        )

        entry = DatasetEntry.objects.get(
            office__key='monitoring',
            key='monitoring',
        )
        self.assertEqual(entry.value, '')
        self.assertEqual(len(entry.rows), 1)
        self.assertEqual(entry.rows[0]['trainer'], 'Ana Reyes')
        self.assertEqual(entry.workbook_name, 'second.xlsx')
        self.assertEqual(
            entry.workbook.name,
            'datasets/monitoring/monitoring.xlsx',
        )

    def test_program_status_uses_one_workbook_for_three_rows(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')
        edit_url = reverse('dataset_edit', args=['programs', 'status'])

        response = self.client.post(
            edit_url,
            {
                'workbook': make_fields_workbook(),
                'note': 'FY2026 program counts',
            },
        )
        self.assertEqual(response.status_code, 302)

        entries = DatasetEntry.objects.filter(office__key='programs')
        self.assertEqual(entries.count(), 1)
        entry = entries.get()
        self.assertEqual(entry.key, 'status')
        self.assertEqual(entry.value, '')
        self.assertEqual(entry.workbook_name, 'program-status.xlsx')
        values = {row['key']: row['value'] for row in entry.rows}
        self.assertEqual(
            values,
            {'approved': '112', 'implemented': '88', 'ongoing': '55'},
        )

        page = self.client.get(reverse('registrar'))
        self.assertContains(page, 'program-tile__value">112<')
        self.assertContains(page, 'program-tile__value">88<')
        self.assertContains(page, 'program-tile__value">55<')
        self.assertContains(page, 'FY2026 program counts')
        self.assertContains(
            page,
            reverse('dataset_edit', args=['programs', 'status']),
        )
        self.assertNotContains(page, 'data-dataset-title="Approved Programs"')

    def test_program_status_labels_can_sit_on_a_later_sheet(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['programs', 'status']),
            {'workbook': make_fields_workbook(summary_sheet=True)},
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='programs')
        values = {row['key']: row['value'] for row in entry.rows}
        self.assertEqual(
            values,
            {'approved': '112', 'implemented': '88', 'ongoing': '55'},
        )

    def test_program_labels_ignore_case_spacing_and_hyphens(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['programs', 'status']),
            {
                'workbook': make_fields_workbook(
                    {
                        'APPROVED PROGRAMS': '140',
                        'Implemented  Programs': '96',
                        'ON GOING PROGRAMS': '61',
                    }
                )
            },
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='programs')
        values = {row['key']: row['value'] for row in entry.rows}
        self.assertEqual(
            values,
            {'approved': '140', 'implemented': '96', 'ongoing': '61'},
        )

    def test_program_labels_can_sit_above_their_numbers(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        workbook = Workbook()
        sheet = workbook.active
        sheet.append(
            [
                'STATUS OF THE PROGRAM',
                'APPROVED PROGRAMS ',
                'IMPLEMENTED PROGRAMS',
                'ON GOING PROGRAMS ',
            ]
        )
        sheet.append(['No. of PROGRAMS', 27, 26, 1])
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()

        response = self.client.post(
            reverse('dataset_edit', args=['programs', 'status']),
            {
                'workbook': SimpleUploadedFile(
                    'STATUS OF THE PROGRAMS.xlsx',
                    buffer.getvalue(),
                    content_type=XLSX_CONTENT_TYPE,
                ),
            },
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='programs')
        values = {row['key']: row['value'] for row in entry.rows}
        self.assertEqual(
            values,
            {'approved': '27', 'implemented': '26', 'ongoing': '1'},
        )

    def test_blank_program_template_does_not_store_guide_text(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        download = self.client.get(
            reverse('dataset_workbook', args=['programs', 'status'])
        )
        response = self.client.post(
            reverse('dataset_edit', args=['programs', 'status']),
            {
                'workbook': SimpleUploadedFile(
                    'status.xlsx',
                    b''.join(download.streaming_content),
                    content_type=XLSX_CONTENT_TYPE,
                ),
            },
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='programs')
        values = {row['key']: row['value'] for row in entry.rows}
        self.assertEqual(
            values,
            {'approved': '', 'implemented': '', 'ongoing': ''},
        )

    def test_program_status_template_lists_every_label(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.get(
            reverse('dataset_workbook', args=['programs', 'status'])
        )

        self.assertEqual(response.status_code, 200)
        workbook = load_workbook(
            BytesIO(b''.join(response.streaming_content)),
        )
        sheet = workbook['Program status']
        labels = [
            sheet.cell(row=row, column=1).value for row in range(4, 7)
        ]
        self.assertEqual(
            labels,
            ['Approved Programs', 'Implemented Programs', 'On-Going Programs'],
        )
        workbook.close()

    def test_program_status_accepts_partial_label_upload(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['programs', 'status']),
            {
                'workbook': make_fields_workbook(
                    {'Approved Programs': '112'},
                ),
            },
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='programs')
        values = {row['key']: row['value'] for row in entry.rows}
        self.assertEqual(
            values,
            {'approved': '112', 'implemented': '', 'ongoing': ''},
        )

    def test_program_status_rejects_a_workbook_without_labels(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['programs', 'status']),
            {
                'workbook': make_fields_workbook({'Something Else': '112'}),
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'None of the expected labels were found')
        self.assertFalse(
            DatasetEntry.objects.filter(office__key='programs').exists()
        )

    def test_special_clients_uses_shared_office_permission(self):
        response = self.client.get(reverse('special_clients'))
        self.assertNotContains(response, 'edit-strip')

    def test_special_clients_workbook_accepts_group_names(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = 'Special client groups'
        sheet.append(['Name', 'Enrolled', 'Graduates'])
        sheet.append(['4Ps Beneficiaries', 10, 4])
        sheet.append(['PWD Beneficiaries', 5, 2])
        buffer = BytesIO()
        workbook.save(buffer)
        buffer.seek(0)

        response = self.client.post(
            reverse('dataset_edit', args=['special-clients', 'client_groups']),
            {
                'workbook': SimpleUploadedFile(
                    'clients.xlsx',
                    buffer.read(),
                    content_type=XLSX_CONTENT_TYPE,
                ),
            },
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(
            office__key='special-clients',
            key='client_groups',
        )
        self.assertEqual(
            [row['name'] for row in entry.rows],
            ['4Ps Beneficiaries', 'PWD Beneficiaries'],
        )
        self.assertEqual(entry.rows[0]['enrolled'], '10')
        self.assertEqual(entry.rows[0]['graduates'], '4')

        page = self.client.get(reverse('special_clients'))
        self.assertContains(page, 'Edit list')
        self.assertContains(page, '15')
        self.assertContains(page, '6')
        self.assertContains(page, '21')
