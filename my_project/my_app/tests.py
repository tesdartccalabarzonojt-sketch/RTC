import json
import tempfile
from datetime import date, timedelta
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from openpyxl import Workbook

from . import autosync, sheets
from .excel import XLSX_CONTENT_TYPE
from .models import ActionItem, DatasetEntry, Meeting, Office, StaffProfile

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

    def test_dashboard_tile_opens_rtc_meet(self):
        response = self.client.get(reverse('home'))

        self.assertContains(response, 'RTC MEET')
        self.assertContains(response, reverse('rtc_meet'))

    def test_rtc_meet_page_renders_the_tracker(self):
        response = self.client.get(reverse('rtc_meet'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'RTC-MEET')
        self.assertContains(response, 'Meeting Registry')
        self.assertContains(response, 'Action Tracker')
        self.assertContains(response, reverse('home'))
        self.assertContains(response, 'page-rtc-meet')
        self.assertContains(response, 'css/pages/rtc-meet/main.css')
        self.assertContains(response, 'js/pages/rtc_meet/main.js')
        self.assertContains(response, 'data-rtc-view')
        self.assertContains(response, 'data-rtc-modal')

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


class RtcMeetAccessTests(TestCase):
    """The RTC-MEET register is read-only for visitors and role-gated by account."""

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(
            username='rtc-admin',
            email='rtc-admin@example.com',
            password='Rtc-Admin-Pass-2026',
        )

        cls.staff = User.objects.create_user(
            username='rtc-staff',
            password='Rtc-Staff-Pass-2026',
            first_name='Mara',
            last_name='Ocampo',
        )
        StaffProfile.objects.create(user=cls.staff)

        cls.unassigned = User.objects.create_user(
            username='rtc-visitor',
            password='Rtc-Visitor-Pass-2026',
        )

    def post_api(self, payload):
        return self.client.post(
            reverse('rtc_meet_api'),
            data=json.dumps(payload),
            content_type='application/json',
        )

    def test_page_renders_account_payloads(self):
        response = self.client.get(reverse('rtc_meet'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="rtc-meet-data"')
        self.assertContains(response, 'id="rtc-meet-config"')
        self.assertContains(response, 'RTC-MEET-2026-001')
        self.assertContains(response, 'csrfmiddlewaretoken')

    def test_anonymous_config_is_read_only_preview(self):
        response = self.client.get(reverse('rtc_meet'))

        config = response.context['rtc_meet_config']
        self.assertFalse(config['authenticated'])
        self.assertFalse(config['can_register'])
        self.assertFalse(config['can_approve'])
        self.assertContains(response, 'Preview mode')
        self.assertContains(response, 'Workspace access')

    def test_staff_config_can_register_but_not_approve(self):
        self.client.login(username='rtc-staff', password='Rtc-Staff-Pass-2026')
        response = self.client.get(reverse('rtc_meet'))

        config = response.context['rtc_meet_config']
        self.assertTrue(config['can_register'])
        self.assertFalse(config['can_approve'])
        self.assertContains(response, 'Staff access')
        self.assertNotContains(response, 'Workspace access')

    def test_administrator_config_can_register_and_approve(self):
        self.client.login(username='rtc-admin', password='Rtc-Admin-Pass-2026')
        response = self.client.get(reverse('rtc_meet'))

        config = response.context['rtc_meet_config']
        self.assertTrue(config['can_register'])
        self.assertTrue(config['can_approve'])
        self.assertContains(response, 'Administrator access')

    def test_unassigned_account_is_read_only(self):
        self.client.login(username='rtc-visitor', password='Rtc-Visitor-Pass-2026')
        response = self.client.get(reverse('rtc_meet'))

        config = response.context['rtc_meet_config']
        self.assertTrue(config['authenticated'])
        self.assertFalse(config['can_register'])
        self.assertContains(response, 'Read-only')

        blocked = self.post_api({
            'action': 'meeting-create',
            'title': 'Blocked meeting',
            'type': 'Staff Meeting / General Assembly',
            'unit': 'Management Committee',
            'date': '2026-12-20',
        })
        self.assertEqual(blocked.status_code, 403)

    def test_anonymous_cannot_post_to_register(self):
        response = self.post_api({
            'action': 'meeting-create',
            'title': 'Anonymous meeting',
            'type': 'Staff Meeting / General Assembly',
            'unit': 'Management Committee',
            'date': '2026-12-20',
        })

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Meeting.objects.filter(title='Anonymous meeting').exists())

    def test_staff_can_register_a_meeting_for_approval(self):
        self.client.login(username='rtc-staff', password='Rtc-Staff-Pass-2026')
        response = self.post_api({
            'action': 'meeting-create',
            'title': 'Staff Development Planning',
            'type': 'Planning and Programming Meeting',
            'unit': 'Administrative, Financial & Support Section',
            'date': '2026-12-20',
            'venue': 'Training Room 1',
            'attendees': 9,
        })

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body['ok'])
        meeting = Meeting.objects.get(reference=body['created'])
        self.assertEqual(meeting.approval, 'For Approval')
        self.assertEqual(meeting.created_by, self.staff)
        self.assertEqual(meeting.attendees, 9)
        self.assertIn(
            'Staff Development Planning',
            [row['title'] for row in body['meetings']],
        )

    def test_staff_cannot_approve_meetings(self):
        self.client.login(username='rtc-staff', password='Rtc-Staff-Pass-2026')

        response = self.post_api({
            'action': 'meeting-approve',
            'reference': 'RTC-MEET-2026-003',
        })

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            Meeting.objects.get(reference='RTC-MEET-2026-003').approval,
            'For Approval',
        )

    def test_administrator_can_approve_meetings(self):
        self.client.login(username='rtc-admin', password='Rtc-Admin-Pass-2026')

        response = self.post_api({
            'action': 'meeting-approve',
            'reference': 'RTC-MEET-2026-003',
        })

        self.assertEqual(response.status_code, 200)
        meeting = Meeting.objects.get(reference='RTC-MEET-2026-003')
        self.assertEqual(meeting.approval, 'Approved')
        self.assertEqual(meeting.approved_by, self.admin)
        self.assertIsNotNone(meeting.approved_at)

    def test_staff_can_add_and_update_action_items(self):
        self.client.login(username='rtc-staff', password='Rtc-Staff-Pass-2026')

        created = self.post_api({
            'action': 'action-create',
            'meeting': 'RTC-MEET-2026-001',
            'task': 'Prepare the Q1 monitoring plan',
            'owner': 'Monitoring Unit',
            'due': '2027-01-15',
            'priority': 'High',
        })

        self.assertEqual(created.status_code, 200)
        reference = created.json()['created']
        self.assertTrue(reference.startswith('ACT-2027-'))

        updated = self.post_api({
            'action': 'action-update',
            'reference': reference,
            'progress': 100,
            'status': 'Completed',
            'update': 'Plan submitted for verification.',
        })

        self.assertEqual(updated.status_code, 200)
        action = ActionItem.objects.get(reference=reference)
        # A reported 100% still needs evaluator verification before closure.
        self.assertEqual(action.status, 'Ongoing')
        self.assertEqual(action.progress, 100)
        self.assertEqual(action.updated_by, self.staff)

    def test_meeting_create_validates_the_payload(self):
        self.client.login(username='rtc-staff', password='Rtc-Staff-Pass-2026')

        response = self.post_api({
            'action': 'meeting-create',
            'title': 'Missing date',
            'type': 'Staff Meeting / General Assembly',
            'unit': 'Management Committee',
            'date': 'not-a-date',
        })

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['ok'])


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
        response = self.client.post(
            reverse('staff_create'),
            {
                'username': 'newstaff',
                'first_name': 'New',
                'last_name': 'Staff',
                'email': 'new@example.com',
                'offices': ['registrar', 'utpras'],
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
        self.assertEqual(
            keys,
            {
                'monitoring',
                'scholarship',
                'learners',
                'programs',
                'special-clients',
                'utpras',
            },
        )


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
        self.assertNotContains(response, 'Download template')
        self.assertNotContains(response, 'Download workbook')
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

    def test_workbook_download_without_upload_returns_404(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.get(
            reverse('dataset_workbook', args=['utpras', 'count'])
        )

        self.assertEqual(response.status_code, 404)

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
                self.assertEqual(response.status_code, 404)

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

    def test_blank_program_status_upload_keeps_values_empty(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['programs', 'status']),
            {
                'workbook': make_fields_workbook(
                    {
                        'Approved Programs': None,
                        'Implemented Programs': None,
                        'On-Going Programs': None,
                    }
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

    def test_program_status_edit_page_lists_every_label(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.get(
            reverse('dataset_edit', args=['programs', 'status'])
        )

        self.assertEqual(response.status_code, 200)
        for label in (
            'Approved Programs',
            'Implemented Programs',
            'On-Going Programs',
        ):
            self.assertContains(response, label)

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

    def test_upload_maps_the_column_under_a_merged_header(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        workbook = Workbook()
        sheet = workbook.active
        sheet.append(['NO.', 'PROGRAM TITLE', 'DURATION', 'RECOGNITION NO. (MCC)'])
        sheet.merge_cells('D1:E1')
        sheet.append([1, 'Basic CNC Lathe Programming', '24 Hours', '20240410ALTATS113324', '- MCC'])
        sheet.append([2, 'Operate CNC Milling Machine', '56 Hours', None, '- MCC'])
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()

        response = self.client.post(
            reverse('dataset_edit', args=['utpras', 'mcc_rpl']),
            {
                'workbook': SimpleUploadedFile(
                    'mcc-rpl.xlsx',
                    buffer.getvalue(),
                    content_type=XLSX_CONTENT_TYPE,
                ),
            },
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='utpras', key='mcc_rpl')
        self.assertEqual(entry.rows[0]['program'], 'Basic CNC Lathe Programming')
        self.assertEqual(entry.rows[0]['certificate_status'], '- MCC')
        self.assertEqual(entry.rows[0]['duration'], '24 Hours')

        page = self.client.get(reverse('utpras_mcc_rpl'))
        self.assertContains(page, 'Basic CNC Lathe Programming')
        self.assertContains(page, '2 total')
        self.assertContains(page, '(100%)')

    def test_headerless_table_skips_the_numbering_column(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        workbook = Workbook()
        sheet = workbook.active
        sheet.append([1, 'Basic CNC Lathe Programming'])
        sheet.append([2, 'Operate CNC Milling Machine'])
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()

        response = self.client.post(
            reverse('dataset_edit', args=['utpras', 'mcc_rpl']),
            {
                'workbook': SimpleUploadedFile(
                    'mcc-rpl.xlsx',
                    buffer.getvalue(),
                    content_type=XLSX_CONTENT_TYPE,
                ),
            },
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='utpras', key='mcc_rpl')
        self.assertEqual(
            [row['program'] for row in entry.rows],
            ['Basic CNC Lathe Programming', 'Operate CNC Milling Machine'],
        )

    def test_registered_diploma_shows_the_count_and_year_chart(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        workbook = Workbook()
        sheet = workbook.active
        sheet.append(['PROGRAM TITLE', 'DATE ISSUED'])
        sheet.append(['Diploma of Technology', date(2021, 12, 31)])
        sheet.append(['Diploma in Industrial Arts', date(2023, 6, 1)])
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()

        response = self.client.post(
            reverse('dataset_edit', args=['utpras', 'registered_diploma']),
            {
                'workbook': SimpleUploadedFile(
                    'diploma.xlsx',
                    buffer.getvalue(),
                    content_type=XLSX_CONTENT_TYPE,
                ),
            },
        )

        self.assertEqual(response.status_code, 302)
        page = self.client.get(reverse('utpras_registered_diploma'))
        self.assertContains(page, 'No. of Registered Diploma Programs')
        self.assertContains(page, 'Registered diplomas by year')
        self.assertContains(page, '2 total')
        self.assertContains(page, '2021')
        self.assertContains(page, '2023')


class ComplianceAuditEditTests(TestCase):
    """One editor updates the Assessment and UTPRAS audit datasets together."""

    SHEET_URL = 'https://docs.google.com/spreadsheets/d/AUDIT123/edit#gid=0'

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
        cls.auditor = User.objects.create_user(
            username='auditor',
            password='Rtc-Audit-Pass-2026',
        )
        profile = StaffProfile.objects.create(user=cls.auditor)
        profile.offices.set([Office.objects.get(key='utpras')])
        cls.observer = User.objects.create_user(
            username='observer',
            password='Rtc-Audit-Pass-2026',
        )
        StaffProfile.objects.create(user=cls.observer)

    def setUp(self):
        for path in Path(self._media.name).rglob('*'):
            if path.is_file():
                path.unlink()

    def _audit_buffer(self):
        workbook = Workbook()
        assessment = workbook.active
        assessment.title = 'Assessment'
        assessment.append(['QUALIFICATIONS', 'Year of Assessment'])
        assessment.append(['Cookery NC II', '2025'])
        utpras = workbook.create_sheet('UTPRAS')
        utpras.append(['QUALIFICATIONS', 'Year of Audit'])
        utpras.append(['Bread and Pastry NC II', '2026'])
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()
        buffer.seek(0)
        return buffer

    def _audit_workbook(self, filename='compliance-audit.xlsx'):
        return SimpleUploadedFile(
            filename,
            self._audit_buffer().getvalue(),
            content_type=XLSX_CONTENT_TYPE,
        )

    def _entries(self):
        return {
            entry.office.key: entry
            for entry in DatasetEntry.objects.filter(
                key='dataset',
                office__key__in=('assessment', 'utpras'),
            )
        }

    def test_audit_page_shows_one_edit_button_for_both_tabs(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')
        edit_url = reverse('compliance_audit_edit')

        for page_url in (
            reverse('compliance_audit'),
            reverse('compliance_audit_assessment'),
        ):
            with self.subTest(page=page_url):
                response = self.client.get(page_url)
                html = response.content.decode()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(html.count(edit_url), 1)
                self.assertNotContains(
                    response,
                    reverse('dataset_edit', args=['utpras', 'dataset']),
                )
                self.assertNotContains(
                    response,
                    reverse(
                        'dataset_edit',
                        args=['assessment', 'dataset'],
                    ),
                )

    def test_anonymous_account_is_sent_to_login(self):
        response = self.client.get(reverse('compliance_audit_edit'))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_audit_pages_are_not_cached_by_the_browser(self):
        for page_url in (
            reverse('compliance_audit'),
            reverse('compliance_audit_assessment'),
        ):
            with self.subTest(page=page_url):
                response = self.client.get(page_url)
                self.assertIn('no-store', response['Cache-Control'])

    def test_combined_editor_offers_one_update_for_both_tabs(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.get(reverse('compliance_audit_edit'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Assessment &amp; UTPRAS datasets')
        self.assertContains(response, 'Connect one Google Sheet')
        self.assertContains(response, 'Upload one workbook for both tabs')
        self.assertContains(response, 'name="workbook"')
        self.assertContains(response, 'name="sheet_url"')
        self.assertNotContains(response, 'Expected columns')
        self.assertNotContains(response, 'saved record')

    def test_unassigned_account_cannot_open_the_editor(self):
        self.client.login(username='observer', password='Rtc-Audit-Pass-2026')

        response = self.client.get(reverse('compliance_audit_edit'))

        self.assertEqual(response.status_code, 403)

    def test_one_upload_updates_both_tabs(self):
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('compliance_audit_edit'),
            {
                'workbook': self._audit_workbook(),
                'note': 'Assessment and UTPRAS refresh',
            },
        )

        self.assertEqual(response.status_code, 302)
        entries = self._entries()
        self.assertEqual(
            [row['qualification'] for row in entries['assessment'].rows],
            ['Cookery NC II'],
        )
        self.assertEqual(
            [row['qualification'] for row in entries['utpras'].rows],
            ['Bread and Pastry NC II'],
        )
        for entry in entries.values():
            self.assertEqual(entry.workbook_name, 'compliance-audit.xlsx')
            self.assertEqual(entry.note, 'Assessment and UTPRAS refresh')
            self.assertTrue(entry.workbook)
            self.assertEqual(entry.updated_by, self.admin)

        page = self.client.get(reverse('compliance_audit'))
        self.assertContains(page, 'Bread and Pastry NC II')
        page = self.client.get(reverse('compliance_audit_assessment'))
        self.assertContains(page, 'Cookery NC II')

    def test_upload_only_touches_the_offices_the_account_can_edit(self):
        self.client.login(username='auditor', password='Rtc-Audit-Pass-2026')

        response = self.client.get(reverse('compliance_audit_edit'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Assessed Qualifications')

        page = self.client.get(reverse('compliance_audit'))
        self.assertContains(page, 'Edit UTPRAS')
        self.assertNotContains(page, 'Edit Assessment &amp; UTPRAS')

        response = self.client.post(
            reverse('compliance_audit_edit'),
            {'workbook': self._audit_workbook()},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            list(self._entries()),
            ['utpras'],
        )
        entry = self._entries()['utpras']
        self.assertEqual(
            [row['qualification'] for row in entry.rows],
            ['Bread and Pastry NC II'],
        )

    @patch('my_app.sheets.fetch_workbook')
    def test_one_sheet_sync_updates_both_tabs(self, fetch_workbook):
        fetch_workbook.side_effect = lambda _url: self._audit_buffer()
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('compliance_audit_edit'),
            {'action': 'sync_sheet', 'sheet_url': self.SHEET_URL},
        )

        self.assertEqual(response.status_code, 302)
        fetch_workbook.assert_called_once_with(self.SHEET_URL)
        entries = self._entries()
        self.assertEqual(entries['assessment'].sheet_tab, 'Assessment')
        self.assertEqual(entries['utpras'].sheet_tab, 'UTPRAS')
        self.assertEqual(
            [row['qualification'] for row in entries['assessment'].rows],
            ['Cookery NC II'],
        )
        self.assertEqual(
            [row['qualification'] for row in entries['utpras'].rows],
            ['Bread and Pastry NC II'],
        )
        for entry in entries.values():
            self.assertEqual(entry.sheet_url, self.SHEET_URL)
            self.assertIsNotNone(entry.sheet_synced_at)
            self.assertFalse(entry.workbook)

    @patch('my_app.sheets.fetch_workbook')
    def test_sheet_without_audit_columns_saves_nothing(self, fetch_workbook):
        workbook = Workbook()
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()
        buffer.seek(0)
        fetch_workbook.return_value = buffer
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('compliance_audit_edit'),
            {'action': 'sync_sheet', 'sheet_url': self.SHEET_URL},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Assessed Qualifications: The workbook')
        self.assertFalse(DatasetEntry.objects.filter(key='dataset').exists())

    def test_disconnect_removes_the_link_and_saved_data(self):
        for office_key in ('assessment', 'utpras'):
            DatasetEntry.objects.create(
                office=Office.objects.get(key=office_key),
                key='dataset',
                rows=[{'qualification': 'Sample NC II', 'year': '2025'}],
                sheet_url=self.SHEET_URL,
                sheet_tab='Audit',
                sheet_synced_at=timezone.now(),
                updated_by=self.admin,
            )
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('compliance_audit_edit'),
            {'action': 'disconnect_sheet'},
        )

        self.assertEqual(response.status_code, 302)
        for entry in self._entries().values():
            self.assertEqual(entry.sheet_url, '')
            self.assertEqual(entry.sheet_tab, '')
            self.assertIsNone(entry.sheet_synced_at)
            self.assertEqual(entry.rows, [])
            self.assertEqual(entry.value, '')
            self.assertEqual(entry.updated_by, self.admin)

        page = self.client.get(reverse('compliance_audit'))
        self.assertNotContains(page, 'Sample NC II')

    def test_uploading_a_workbook_clears_the_sheet_link(self):
        for office_key in ('assessment', 'utpras'):
            DatasetEntry.objects.create(
                office=Office.objects.get(key=office_key),
                key='dataset',
                rows=[{'qualification': 'Old NC II', 'year': '2024'}],
                sheet_url=self.SHEET_URL,
                sheet_tab='Audit',
                sheet_synced_at=timezone.now(),
                updated_by=self.admin,
            )
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self.client.post(
            reverse('compliance_audit_edit'),
            {'workbook': self._audit_workbook()},
        )

        self.assertEqual(response.status_code, 302)
        for entry in self._entries().values():
            self.assertEqual(entry.sheet_url, '')
            self.assertEqual(entry.sheet_tab, '')
            self.assertIsNone(entry.sheet_synced_at)


class GoogleSheetLinkTests(SimpleTestCase):
    """Normalizes pasted Google Sheets links to their workbook export."""

    def test_edit_link_becomes_workbook_export(self):
        self.assertEqual(
            sheets.normalize_url(
                'https://docs.google.com/spreadsheets/d/ABC123/edit#gid=42'
            ),
            'https://docs.google.com/spreadsheets/d/ABC123'
            '/export?format=xlsx',
        )

    def test_published_link_becomes_published_workbook(self):
        self.assertEqual(
            sheets.normalize_url(
                'https://docs.google.com/spreadsheets/d/e/2PACX-abc/pubhtml?gid=5'
            ),
            'https://docs.google.com/spreadsheets/d/e/2PACX-abc'
            '/pub?output=xlsx',
        )

    def test_csv_fallback_keeps_the_gid(self):
        self.assertEqual(
            sheets.csv_url(
                'https://docs.google.com/spreadsheets/d/ABC123/edit#gid=42'
            ),
            'https://docs.google.com/spreadsheets/d/ABC123'
            '/export?format=csv&gid=42',
        )

    def test_existing_csv_link_is_kept(self):
        link = (
            'https://docs.google.com/spreadsheets/d/ABC123/export'
            '?format=csv&gid=1'
        )
        self.assertEqual(sheets.normalize_url(link), link)
        self.assertEqual(sheets.csv_url(link), link)

    def test_other_hosts_are_rejected(self):
        with self.assertRaisesMessage(ValueError, 'Use a Google Sheets link'):
            sheets.normalize_url('https://example.com/spreadsheets/d/ABC/edit')

    def test_other_google_documents_are_rejected(self):
        with self.assertRaisesMessage(
            ValueError, 'does not point to a Google Sheet'
        ):
            sheets.normalize_url('https://docs.google.com/document/d/ABC/edit')

    def test_blank_link_is_rejected(self):
        with self.assertRaisesMessage(ValueError, 'Paste the Google Sheet link'):
            sheets.normalize_url('   ')


class GoogleSheetFetchTests(SimpleTestCase):
    """Downloads bypass Google's cached export so edits show up immediately."""

    @patch('my_app.sheets.urlopen')
    def test_download_asks_google_for_a_fresh_copy(self, urlopen):
        workbook = Workbook()
        workbook.active.append(['QUALIFICATIONS'])
        workbook.active.append(['Cookery NC II'])
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()

        response = MagicMock()
        response.geturl.return_value = (
            'https://docs.google.com/spreadsheets/d/ABC123/export?format=xlsx'
        )
        response.headers.get.return_value = XLSX_CONTENT_TYPE
        response.read.return_value = buffer.getvalue()
        urlopen.return_value.__enter__.return_value = response

        result = sheets.fetch_workbook(
            'https://docs.google.com/spreadsheets/d/ABC123/edit#gid=0'
        )

        self.assertIsInstance(result, BytesIO)
        request = urlopen.call_args.args[0]
        self.assertIn('format=xlsx', request.full_url)
        self.assertIn('_fresh=', request.full_url)
        headers = dict(request.headers)
        self.assertEqual(headers.get('Cache-control'), 'no-cache, no-store')
        self.assertEqual(headers.get('Pragma'), 'no-cache')


class GoogleSheetSyncTests(TestCase):
    """Staff connect a dataset to a link-shared sheet and sync its rows."""

    SHEET_URL = 'https://docs.google.com/spreadsheets/d/SHEET123/edit#gid=0'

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
        cls.unassigned = User.objects.create_user(
            username='observer',
            password='Rtc-Staff-Pass-2026',
        )
        StaffProfile.objects.create(user=cls.unassigned)

    def setUp(self):
        for path in Path(self._media.name).rglob('*'):
            if path.is_file():
                path.unlink()

    def _sync(
        self,
        workbook=None,
        sheet_url=None,
        sheet_tab='',
        office='monitoring',
        key='monitoring',
    ):
        data = {
            'action': 'sync_sheet',
            'sheet_url': sheet_url or self.SHEET_URL,
        }
        if sheet_tab:
            data['sheet_tab'] = sheet_tab
        return self.client.post(
            reverse('dataset_edit', args=[office, key]),
            data,
        )

    def _multitab_workbook(self):
        workbook = Workbook()
        assessment = workbook.active
        assessment.title = 'Assessment'
        assessment.append(['QUALIFICATIONS', 'Year of Assessment'])
        assessment.append(['Cookery NC II', '2025'])
        utpras = workbook.create_sheet('UTPRAS')
        utpras.append(['QUALIFICATIONS', 'Year of Audit'])
        utpras.append(['Bread and Pastry NC II', '2026'])
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()
        buffer.seek(0)
        return buffer

    def _multitab_value_workbook(self):
        workbook = Workbook()
        assessment = workbook.active
        assessment.title = 'Assessment'
        assessment['A1'] = 'Value'
        assessment['B1'] = 40
        utpras = workbook.create_sheet('UTPRAS')
        utpras['A1'] = 'Value'
        utpras['B1'] = 75
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()
        buffer.seek(0)
        return buffer

    def test_editor_shows_the_sheet_connection_form(self):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.get(
            reverse('dataset_edit', args=['monitoring', 'monitoring'])
        )

        self.assertContains(response, 'Connect a Google Sheet')
        self.assertContains(response, 'Connect &amp; sync')
        self.assertContains(response, 'name="sheet_url"')
        self.assertContains(response, 'name="sheet_tab"')

    @patch('my_app.sheets.fetch_workbook')
    def test_staff_sync_imports_table_rows(self, fetch_workbook):
        fetch_workbook.return_value = make_table_workbook()
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self._sync()

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(
            office__key='monitoring',
            key='monitoring',
        )
        self.assertEqual(len(entry.rows), 2)
        self.assertEqual(entry.rows[0]['slots'], '25')
        self.assertEqual(entry.rows[0]['trainer'], 'Maria Santos')
        self.assertEqual(entry.rows[1]['status'], 'Planned')
        self.assertEqual(entry.sheet_url, self.SHEET_URL)
        self.assertEqual(entry.sheet_tab, 'Implementation')
        self.assertIsNotNone(entry.sheet_synced_at)
        self.assertFalse(entry.workbook)
        self.assertEqual(entry.workbook_name, '')
        self.assertEqual(entry.updated_by, self.staff)

        page = self.client.get(reverse('registrar'))
        self.assertContains(page, 'Maria Santos')

    @patch('my_app.sheets.fetch_workbook')
    def test_sync_replaces_an_uploaded_workbook(self, fetch_workbook):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')
        self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {'workbook': make_table_workbook()},
        )
        entry = DatasetEntry.objects.get(office__key='monitoring')
        workbook_name = entry.workbook.name
        self.assertTrue(entry.workbook.storage.exists(workbook_name))

        fetch_workbook.return_value = make_table_workbook()
        response = self._sync()

        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertFalse(entry.workbook)
        self.assertFalse(entry.workbook.storage.exists(workbook_name))
        self.assertEqual(entry.sheet_url, self.SHEET_URL)

    @patch('my_app.sheets.fetch_workbook')
    def test_admin_syncs_field_values_for_program_status(self, fetch_workbook):
        fetch_workbook.return_value = make_fields_workbook()
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self._sync(office='programs', key='status')

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='programs', key='status')
        values = {row['key']: row['value'] for row in entry.rows}
        self.assertEqual(
            values,
            {'approved': '112', 'implemented': '88', 'ongoing': '55'},
        )
        self.assertEqual(entry.sheet_url, self.SHEET_URL)

    @patch('my_app.sheets.fetch_workbook')
    def test_admin_syncs_single_value_dataset(self, fetch_workbook):
        fetch_workbook.return_value = make_workbook(value='321')
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self._sync(office='learners', key='records')

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='learners', key='records')
        self.assertEqual(entry.value, '321')
        self.assertEqual(entry.rows, [])

    @patch('my_app.sheets.fetch_workbook')
    def test_sync_reads_the_tab_matching_each_dataset(self, fetch_workbook):
        fetch_workbook.side_effect = lambda _url: self._multitab_workbook()
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self._sync(office='utpras', key='dataset')

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='utpras', key='dataset')
        self.assertEqual(entry.sheet_tab, 'UTPRAS')
        self.assertEqual(
            [row['qualification'] for row in entry.rows],
            ['Bread and Pastry NC II'],
        )

        response = self._sync(office='assessment', key='dataset')

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='assessment', key='dataset')
        self.assertEqual(entry.sheet_tab, 'Assessment')
        self.assertEqual(
            [row['qualification'] for row in entry.rows],
            ['Cookery NC II'],
        )

    @patch('my_app.sheets.fetch_workbook')
    def test_single_value_sync_prefers_the_office_tab(self, fetch_workbook):
        fetch_workbook.return_value = self._multitab_value_workbook()
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self._sync(office='utpras', key='count')

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='utpras', key='count')
        self.assertEqual(entry.value, '75')
        self.assertEqual(entry.sheet_tab, 'UTPRAS')

        response = self._sync(office='assessment', key='count')

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='assessment', key='count')
        self.assertEqual(entry.value, '40')
        self.assertEqual(entry.sheet_tab, 'Assessment')

    @patch('my_app.sheets.fetch_workbook')
    def test_explicit_worksheet_pins_the_tab(self, fetch_workbook):
        workbook = Workbook()
        first = workbook.active
        first.title = 'Summary'
        first.append(HEADERS)
        first.append([25, None, None, 'Maria Santos', 'On-Going'])
        second = workbook.create_sheet('UTPRAS records')
        second.append(HEADERS)
        second.append([30, None, None, 'Jose Cruz', 'Planned'])
        buffer = BytesIO()
        workbook.save(buffer)
        workbook.close()
        buffer.seek(0)
        fetch_workbook.return_value = buffer
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self._sync(sheet_tab='UTPRAS records')

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='monitoring')
        self.assertEqual(entry.sheet_tab, 'UTPRAS records')
        self.assertEqual([row['trainer'] for row in entry.rows], ['Jose Cruz'])

    @patch('my_app.sheets.fetch_workbook')
    def test_unknown_worksheet_lists_the_available_tabs(self, fetch_workbook):
        fetch_workbook.return_value = self._multitab_workbook()
        self.client.login(username='admin', password='Rtc-Admin-Pass-2026')

        response = self._sync(
            office='utpras',
            key='dataset',
            sheet_tab='Nope',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Worksheet &quot;Nope&quot; was not found')
        self.assertContains(response, 'Assessment, UTPRAS')
        self.assertFalse(
            DatasetEntry.objects.filter(office__key='utpras').exists()
        )

    @patch('my_app.sheets.fetch_workbook')
    def test_private_sheet_error_is_shown_on_the_editor(self, fetch_workbook):
        fetch_workbook.side_effect = ValueError(
            'That Google Sheet could not be read. Share it with anyone who has '
            'the link.'
        )
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self._sync()

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'That Google Sheet could not be read')
        self.assertFalse(
            DatasetEntry.objects.filter(office__key='monitoring').exists()
        )

    @patch('my_app.sheets.fetch_workbook')
    def test_non_google_link_is_rejected_before_fetching(self, fetch_workbook):
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self._sync(sheet_url='https://example.com/sheet.csv')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Use a Google Sheets link')
        fetch_workbook.assert_not_called()
        self.assertFalse(
            DatasetEntry.objects.filter(office__key='monitoring').exists()
        )

    def test_unassigned_account_cannot_sync_a_sheet(self):
        self.client.login(username='observer', password='Rtc-Staff-Pass-2026')

        response = self._sync()

        self.assertEqual(response.status_code, 403)
        self.assertFalse(
            DatasetEntry.objects.filter(office__key='monitoring').exists()
        )

    def test_disconnect_removes_saved_data_and_clears_the_link(self):
        DatasetEntry.objects.create(
            office=Office.objects.get(key='monitoring'),
            key='monitoring',
            rows=[{'slots': '25', 'trainer': 'Maria Santos'}],
            sheet_url=self.SHEET_URL,
            sheet_tab='Implementation',
            sheet_synced_at=timezone.now(),
            updated_by=self.staff,
        )
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.post(
            reverse('dataset_edit', args=['monitoring', 'monitoring']),
            {'action': 'disconnect_sheet'},
        )

        self.assertEqual(response.status_code, 302)
        entry = DatasetEntry.objects.get(office__key='monitoring')
        self.assertEqual(entry.sheet_url, '')
        self.assertEqual(entry.sheet_tab, '')
        self.assertIsNone(entry.sheet_synced_at)
        self.assertEqual(entry.rows, [])
        self.assertEqual(entry.value, '')


class SheetAutoSyncTests(TestCase):
    """Linked Google Sheets refresh themselves; nobody presses "Sync now"."""

    SHEET_URL = 'https://docs.google.com/spreadsheets/d/AUTO123/edit#gid=0'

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
        autosync.forget_failures()

    def _entry(self, **overrides):
        values = {
            'office': Office.objects.get(key='monitoring'),
            'key': 'monitoring',
            'rows': [{'slots': '5', 'trainer': 'Old Trainer'}],
            'sheet_url': self.SHEET_URL,
            'sheet_tab': 'Implementation',
            'sheet_synced_at': timezone.now(),
            'updated_by': self.admin,
        }
        values.update(overrides)
        return DatasetEntry.objects.create(**values)

    @patch('my_app.sheets.fetch_workbook')
    def test_workspace_reimports_a_stale_sheet(self, fetch_workbook):
        fetch_workbook.return_value = make_table_workbook()
        self._entry(sheet_synced_at=timezone.now() - timedelta(minutes=10))
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.get(reverse('registrar'))

        self.assertEqual(response.status_code, 200)
        fetch_workbook.assert_called_once_with(self.SHEET_URL)
        entry = DatasetEntry.objects.get(office__key='monitoring')
        self.assertEqual(len(entry.rows), 2)
        self.assertEqual(entry.rows[0]['trainer'], 'Maria Santos')
        self.assertContains(response, 'Maria Santos')
        self.assertContains(response, 'id="sheet-watch"')

    @patch('my_app.sheets.fetch_workbook')
    def test_recently_synced_sheet_is_not_downloaded_again(self, fetch_workbook):
        self._entry()
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        self.client.get(reverse('registrar'))

        fetch_workbook.assert_not_called()

    @patch('my_app.sheets.fetch_workbook')
    def test_page_load_rechecks_a_sheet_checked_seconds_ago(
        self,
        fetch_workbook,
    ):
        fetch_workbook.return_value = make_table_workbook()
        self._entry(sheet_synced_at=timezone.now() - timedelta(seconds=6))
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        response = self.client.get(reverse('registrar'))

        fetch_workbook.assert_called_once_with(self.SHEET_URL)
        self.assertContains(response, 'Maria Santos')

    @patch('my_app.sheets.fetch_workbook')
    def test_polling_waits_before_downloading_again(self, fetch_workbook):
        self._entry(sheet_synced_at=timezone.now() - timedelta(seconds=10))

        response = self.client.get(reverse('sheet_status'))

        self.assertEqual(response.status_code, 200)
        fetch_workbook.assert_not_called()

    @patch('my_app.sheets.fetch_workbook')
    def test_renamed_worksheet_falls_back_to_header_matching(
        self,
        fetch_workbook,
    ):
        fetch_workbook.return_value = make_table_workbook()
        self._entry(
            sheet_tab='Implementation (old name)',
            sheet_synced_at=timezone.now() - timedelta(minutes=10),
        )

        autosync.refresh_linked_sheets(force=True)

        entry = DatasetEntry.objects.get(office__key='monitoring')
        self.assertEqual(len(entry.rows), 2)
        self.assertEqual(entry.rows[0]['trainer'], 'Maria Santos')
        self.assertEqual(entry.sheet_tab, 'Implementation')

    @patch('my_app.sheets.fetch_workbook')
    def test_failed_import_keeps_rows_and_waits_before_retrying(
        self,
        fetch_workbook,
    ):
        fetch_workbook.side_effect = ValueError(
            'That Google Sheet could not be read.'
        )
        self._entry(sheet_synced_at=timezone.now() - timedelta(minutes=10))
        self.client.login(username='monitor', password='Rtc-Staff-Pass-2026')

        for _ in range(2):
            response = self.client.get(reverse('registrar'))
            self.assertEqual(response.status_code, 200)

        self.assertEqual(fetch_workbook.call_count, 1)
        entry = DatasetEntry.objects.get(office__key='monitoring')
        self.assertEqual(entry.rows[0]['trainer'], 'Old Trainer')

    @patch('my_app.sheets.fetch_workbook')
    def test_unchanged_sheet_does_not_change_the_fingerprint(
        self,
        fetch_workbook,
    ):
        fetch_workbook.return_value = make_workbook(value='128')
        entry = self._entry(
            office=Office.objects.get(key='assessment'),
            key='coverage',
            value='128',
            rows=[],
            sheet_tab='',
            sheet_synced_at=timezone.now() - timedelta(minutes=10),
        )

        before = autosync.revision()
        self.assertEqual(autosync.refresh_linked_sheets(), 1)
        self.assertEqual(autosync.revision(), before)

        entry.refresh_from_db()
        self.assertEqual(entry.value, '128')
        self.assertIsNotNone(entry.sheet_synced_at)

    @patch('my_app.sheets.fetch_workbook')
    def test_changed_sheet_updates_the_fingerprint(self, fetch_workbook):
        fetch_workbook.return_value = make_workbook(value='321')
        self._entry(
            office=Office.objects.get(key='assessment'),
            key='coverage',
            value='128',
            rows=[],
            sheet_tab='',
            sheet_synced_at=timezone.now() - timedelta(minutes=10),
        )

        before = autosync.revision()
        autosync.refresh_linked_sheets()

        self.assertNotEqual(autosync.revision(), before)
        entry = DatasetEntry.objects.get(
            office__key='assessment',
            key='coverage',
        )
        self.assertEqual(entry.value, '321')

    def test_workspaces_embed_the_refresh_watch(self):
        version = autosync.revision()
        for name in (
            'registrar',
            'special_clients',
            'compliance_audit',
            'utpras',
        ):
            with self.subTest(page=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'id="sheet-watch"')
                self.assertContains(response, version)

    def test_status_endpoint_reports_a_changed_dataset(self):
        entry = self._entry()

        before = self.client.get(reverse('sheet_status'))
        payload = before.json()
        self.assertEqual(payload['version'], autosync.revision())
        self.assertIn('no-store', before['Cache-Control'])

        entry.rows = [{'slots': '9', 'trainer': 'New Trainer'}]
        entry.save()

        after = self.client.get(reverse('sheet_status'))
        self.assertNotEqual(after.json()['version'], payload['version'])

    @patch('my_app.sheets.fetch_workbook')
    def test_status_endpoint_imports_a_stale_sheet(self, fetch_workbook):
        fetch_workbook.return_value = make_table_workbook()
        self._entry(sheet_synced_at=timezone.now() - timedelta(minutes=10))

        response = self.client.get(reverse('sheet_status'))

        self.assertEqual(response.status_code, 200)
        entry = DatasetEntry.objects.get(office__key='monitoring')
        self.assertEqual(len(entry.rows), 2)
        self.assertEqual(response.json()['version'], autosync.revision())



