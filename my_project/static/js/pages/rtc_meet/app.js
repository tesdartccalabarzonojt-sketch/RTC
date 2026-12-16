import { select, selectAll } from '../../core/dom.js';
import { BokehField } from '../../effects/BokehField.js';
import { Parallax } from '../../effects/Parallax.js';
import { AccountMenu } from '../../ui/AccountMenu.js';
import { NotificationView } from '../../ui/NotificationView.js';
import * as forms from './forms.js';
import * as views from './views.js';
import { downloadFile, escapeHtml, todayISO } from './helpers.js';
import { RtcMeetStore } from './store.js';

const PAGES = ['dashboard', 'meetings', 'actions', 'reports', 'settings'];

function readJson(id) {
    const node = document.getElementById(id);
    if (!node) {
        return null;
    }

    try {
        return JSON.parse(node.textContent);
    } catch {
        return null;
    }
}

/**
 * Composition root for the RTC-MEET workspace. Django owns the records and
 * enforces the role rules; this class renders the registers, wires the tabs,
 * filters, and dialogs, and posts changes through the JSON endpoint.
 */
export function createRtcMeet({ root = document, container = document.body } = {}) {
    const config = {
        authenticated: false,
        role: '',
        can_register: false,
        can_approve: false,
        login_url: '/accounts/login/',
        api_url: '/rtc-meet/api/',
        meeting_types: [],
        action_statuses: [],
        approval_statuses: [],
        today: todayISO(),
        ...(readJson('rtc-meet-config') || {}),
    };
    const data = readJson('rtc-meet-data') || { meetings: [], actions: [] };
    const store = new RtcMeetStore({ data, config });
    const notifier = new NotificationView({ container, duration: 2800 });
    const view = select('[data-rtc-view]', root);
    const modal = select('[data-rtc-modal]', root);
    const dialogTitle = select('[data-rtc-dialog-title]', root);
    const dialogBody = select('[data-rtc-dialog-body]', root);
    const tabs = selectAll('[data-rtc-tab]', root);

    const state = {
        page: 'dashboard',
        meetingFilters: { search: '', type: '', year: '' },
        actionFilters: { status: 'All', search: '' },
    };

    function pageFromHash() {
        const hash = window.location.hash.replace('#', '');
        return PAGES.includes(hash) ? hash : 'dashboard';
    }

    function syncTabs() {
        tabs.forEach((tab) => {
            const active = tab.dataset.rtcTab === state.page;
            tab.classList.toggle('is-active', active);

            if (tab.getAttribute('role') === 'tab') {
                tab.setAttribute('aria-selected', active ? 'true' : 'false');
            } else if (active) {
                tab.setAttribute('aria-current', 'page');
            } else {
                tab.removeAttribute('aria-current');
            }
        });
    }

    function accessNotice() {
        if (config.can_register) {
            return '';
        }

        if (!config.authenticated) {
            return `
                <div class="rtc-access-note" role="status">
                    <span class="rtc-access-note__icon"><i class="fas fa-lock" aria-hidden="true"></i></span>
                    <div class="rtc-access-note__body">
                        <strong>Preview mode</strong>
                        <span>Records are read-only. Sign in with a staff account to register meetings and action items; administrators approve meetings.</span>
                    </div>
                    <a class="rtc-btn rtc-btn--primary" href="${escapeHtml(config.login_url)}"><i class="fas fa-right-to-bracket" aria-hidden="true"></i>Log in</a>
                </div>`;
        }

        if (config.can_approve) {
            return `
                <div class="rtc-access-note" role="status">
                    <span class="rtc-access-note__icon"><i class="fas fa-user-shield" aria-hidden="true"></i></span>
                    <div class="rtc-access-note__body">
                        <strong>Administrator access</strong>
                        <span>You can review and approve meetings. Staff accounts register meetings and update action items.</span>
                    </div>
                </div>`;
        }

        return `
            <div class="rtc-access-note" role="status">
                <span class="rtc-access-note__icon"><i class="fas fa-user-lock" aria-hidden="true"></i></span>
                <div class="rtc-access-note__body">
                    <strong>Read-only access</strong>
                    <span>Your account is not assigned an RTC staff role, so the register is read-only. Ask the administrator for access.</span>
                </div>
            </div>`;
    }

    function render() {
        let markup = '';

        switch (state.page) {
            case 'meetings':
                markup = views.meetingsView(store, state.meetingFilters, config);
                break;
            case 'actions':
                markup = views.actionsView(store, state.actionFilters, config);
                break;
            case 'reports':
                markup = views.reportsView(store, config);
                break;
            case 'settings':
                markup = views.settingsView(store, config);
                break;
            default:
                markup = views.dashboardView(store, config);
                break;
        }

        view.innerHTML = `${accessNotice()}${markup}`;
        syncTabs();
    }

    function setPage(page) {
        state.page = PAGES.includes(page) ? page : 'dashboard';

        if (window.location.hash.replace('#', '') !== state.page) {
            window.history.replaceState(null, '', `#${state.page}`);
        }

        render();
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    function openModal(title, body) {
        dialogTitle.textContent = title;
        dialogBody.innerHTML = body;
        modal.hidden = false;
        document.body.classList.add('rtc-meet-modal-open');

        const firstField = dialogBody.querySelector('input, select, textarea, button');
        if (firstField) {
            firstField.focus();
        }
    }

    function closeModal() {
        modal.hidden = true;
        dialogBody.innerHTML = '';
        document.body.classList.remove('rtc-meet-modal-open');
    }

    function notifyError(error) {
        notifier.show({
            segments: [
                {
                    text:
                        error?.message ||
                        'The RTC-MEET register could not be updated.',
                },
            ],
            icon: 'fa-triangle-exclamation',
        });
    }

    function requireMember() {
        if (config.can_register) {
            return true;
        }

        notifier.show({
            segments: [
                {
                    text: config.can_approve
                        ? 'Administrators can approve meetings, but only staff accounts can register meetings or update action items.'
                        : config.authenticated
                          ? 'Your account has read-only RTC-MEET access.'
                          : 'Sign in with a staff account to register meetings.',
                },
            ],
            icon: 'fa-lock',
        });
        return false;
    }

    function openMeetingForm() {
        if (!requireMember()) {
            return;
        }
        openModal('Register a meeting', forms.meetingFormMarkup(config));
        const form = select('[data-rtc-stepper]', dialogBody);
        if (form) {
            setFormStep(form, 1);
        }
    }

    function openMeetingEdit(id) {
        if (!requireMember()) {
            return;
        }
        const meeting = store.findMeeting(id);
        if (!meeting) {
            return;
        }
        openModal(`Edit meeting ${meeting.id}`, forms.meetingFormMarkup(config, meeting));
        const form = select('[data-rtc-stepper]', dialogBody);
        if (form) {
            setFormStep(form, 1);
        }
    }

    function openMeetingDetail(id) {
        const meeting = store.findMeeting(id);
        if (!meeting) {
            return;
        }
        openModal(meeting.title, forms.meetingDetailMarkup(store, meeting, config));
    }

    function openActionForm(meetingId = '') {
        if (!requireMember()) {
            return;
        }
        openModal(
            'Create action item',
            forms.actionFormMarkup(store, { meetingId }),
        );
    }

    function openActionUpdate(id) {
        if (!requireMember()) {
            return;
        }
        const action = store.findAction(id);
        if (!action) {
            return;
        }
        openModal(
            'Submit action item progress',
            forms.actionUpdateMarkup(action, config),
        );
    }

    function showDetailTab(button) {
        const pane = button.dataset.rtcDetailTab;

        selectAll('[data-rtc-detail-tab]', modal).forEach((tab) => {
            const active = tab === button;
            tab.classList.toggle('is-active', active);
            tab.setAttribute('aria-selected', active ? 'true' : 'false');
        });

        selectAll('[data-rtc-pane]', modal).forEach((section) => {
            section.hidden = section.dataset.rtcPane !== pane;
        });
    }

    function refreshMeetingTable() {
        const containerElement = select('[data-rtc-meeting-table]', view);
        if (containerElement) {
            containerElement.innerHTML = views.meetingTableMarkup(
                views.filterMeetings(store, state.meetingFilters),
            );
        }
    }

    function refreshActionTable() {
        const containerElement = select('[data-rtc-action-table]', view);
        if (containerElement) {
            containerElement.innerHTML = views.actionTableMarkup(
                views.filterActions(store, state.actionFilters),
                config,
            );
        }
    }

    function stepperElements(form) {
        const steps = selectAll('[data-rtc-step]', form);
        return {
            steps,
            indicators: selectAll('[data-rtc-step-indicator]', form),
            count: select('[data-rtc-step-count]', form),
            prev: select('[data-rtc-action="form-prev"]', form),
            next: select('[data-rtc-action="form-next"]', form),
            submit: select('[data-rtc-form-submit]', form),
            total: steps.length,
        };
    }

    function currentFormStep(form) {
        return Number(form?.dataset.currentStep || 1);
    }

    function setFormStep(form, step) {
        const ui = stepperElements(form);
        const total = ui.total || 1;
        const target = Math.min(Math.max(step, 1), total);
        form.dataset.currentStep = String(target);

        ui.steps.forEach((section) => {
            const active = Number(section.dataset.rtcStep) === target;
            section.hidden = !active;
            section.classList.toggle('is-active', active);
        });

        ui.indicators.forEach((indicator) => {
            const value = Number(indicator.dataset.rtcStepIndicator);
            indicator.classList.toggle('is-active', value === target);
            indicator.classList.toggle('is-done', value < target);
        });

        if (ui.count) {
            ui.count.textContent = `Step ${target} of ${total}`;
        }
        if (ui.prev) {
            ui.prev.hidden = target === 1;
        }
        if (ui.next) {
            ui.next.hidden = target === total;
        }
        if (ui.submit) {
            ui.submit.hidden = target !== total;
        }

        const activeStep = ui.steps.find((section) => Number(section.dataset.rtcStep) === target);
        const field = activeStep?.querySelector('input, select, textarea');
        if (field) {
            field.focus({ preventScroll: true });
        }
        dialogBody.scrollTop = 0;
    }

    function validateFormStep(form) {
        const activeStep = select(`[data-rtc-step="${currentFormStep(form)}"]`, form);
        if (!activeStep) {
            return true;
        }
        for (const field of selectAll('input, select, textarea', activeStep)) {
            if (!field.checkValidity()) {
                field.reportValidity();
                field.focus({ preventScroll: true });
                return false;
            }
        }
        return true;
    }

    function applyFilter(element) {
        switch (element.dataset.rtcFilter) {
            case 'meeting-search':
                state.meetingFilters.search = element.value;
                refreshMeetingTable();
                break;
            case 'meeting-type':
                state.meetingFilters.type = element.value;
                refreshMeetingTable();
                break;
            case 'meeting-year':
                state.meetingFilters.year = element.value;
                refreshMeetingTable();
                break;
            case 'action-status':
                state.actionFilters.status = element.value;
                refreshActionTable();
                break;
            case 'action-search':
                state.actionFilters.search = element.value;
                refreshActionTable();
                break;
            default:
                break;
        }
    }

    function meetingPayload(formData) {
        const text = (name) => String(formData.get(name) || '').trim();
        const lines = (name) =>
            text(name)
                .split(/\r?\n/)
                .map((line) => line.trim())
                .filter(Boolean)
                .map((line) => ({ title: line }));
        return {
            title: text('title'),
            type: text('type'),
            date: text('date') || config.today,
            start: text('start'),
            end: text('end'),
            venue: text('venue'),
            unit: text('unit'),
            chair: text('chair'),
            secretariat: text('secretariat'),
            purpose: text('purpose'),
            minutes: text('minutes'),
            attendees: Number(text('attendees')) || 0,
            agenda: lines('agenda'),
            agreements: lines('agreements'),
        };
    }

    async function createMeeting(formData) {
        if (!requireMember()) {
            return;
        }

        const meeting = meetingPayload(formData);

        try {
            const result = await store.addMeeting(meeting);
            closeModal();
            setPage('meetings');
            notifier.show({
                segments: [
                    { text: 'Meeting recorded: ' },
                    { text: result.created, strong: true },
                    { text: ' — awaiting administrator approval.' },
                ],
                icon: 'fa-calendar-check',
            });
        } catch (error) {
            notifyError(error);
        }
    }

    async function saveMeetingEdit(reference, formData) {
        if (!requireMember() || !reference) {
            return;
        }

        try {
            await store.updateMeeting(reference, meetingPayload(formData));
            closeModal();
            render();
            notifier.show({
                segments: [
                    { text: 'Meeting updated: ' },
                    { text: reference, strong: true },
                ],
                icon: 'fa-pen-to-square',
            });
        } catch (error) {
            notifyError(error);
        }
    }

    async function deleteMeeting(reference) {
        if (!config.can_delete || !reference) {
            if (!config.can_delete) {
                notifier.show({
                    segments: [{ text: 'Only staff or administrator accounts can remove meetings.' }],
                    icon: 'fa-lock',
                });
            }
            return;
        }

        const meeting = store.findMeeting(reference);
        const label = meeting ? `${meeting.id} — ${meeting.title}` : reference;
        const confirmed = window.confirm(`Remove meeting ${label}? This will also remove its action items. This cannot be undone.`);
        if (!confirmed) {
            return;
        }

        try {
            await store.deleteMeeting(reference);
            closeModal();
            render();
            notifier.show({
                segments: [
                    { text: 'Meeting removed: ' },
                    { text: reference, strong: true },
                ],
                icon: 'fa-trash',
            });
        } catch (error) {
            notifyError(error);
        }
    }

    async function createAction(formData) {
        if (!requireMember()) {
            return;
        }

        const text = (name) => String(formData.get(name) || '').trim();
        const action = {
            meeting: text('meeting'),
            task: text('task'),
            output: text('output'),
            owner: text('owner'),
            unit: text('unit'),
            due: text('due') || config.today,
            priority: text('priority') || 'Medium',
        };

        try {
            const result = await store.addAction(action);
            closeModal();
            setPage('actions');
            notifier.show({
                segments: [
                    { text: 'Action item created: ' },
                    { text: result.created, strong: true },
                ],
                icon: 'fa-list-check',
            });
        } catch (error) {
            notifyError(error);
        }
    }

    async function deleteAction(reference) {
        if (!config.can_delete || !reference) {
            if (!config.can_delete) {
                notifier.show({
                    segments: [{ text: 'Only staff or administrator accounts can remove action items.' }],
                    icon: 'fa-lock',
                });
            }
            return;
        }

        const action = store.findAction(reference);
        const label = action ? `${action.id} — ${action.task}` : reference;
        const confirmed = window.confirm(`Remove action item ${label}? This cannot be undone.`);
        if (!confirmed) {
            return;
        }

        try {
            await store.deleteAction(reference);
            closeModal();
            render();
            notifier.show({
                segments: [
                    { text: 'Action item removed: ' },
                    { text: reference, strong: true },
                ],
                icon: 'fa-trash',
            });
        } catch (error) {
            notifyError(error);
        }
    }

    async function saveActionProgress(id, formData) {
        if (!requireMember()) {
            return;
        }

        const changes = {
            progress: Number(formData.get('progress')) || 0,
            status: String(formData.get('status') || 'Not Started'),
            update: String(formData.get('update') || '').trim(),
            evidence: String(formData.get('evidence') || '').trim(),
        };

        try {
            await store.updateAction(id, changes);
            closeModal();
            render();
            notifier.show({
                segments: [
                    { text: 'Progress saved for ' },
                    { text: id, strong: true },
                    { text: '. Verification is required for closure.' },
                ],
                icon: 'fa-list-check',
            });
        } catch (error) {
            notifyError(error);
        }
    }

    async function approveMeeting(id) {
        if (!config.can_approve) {
            notifier.show({
                segments: [{ text: 'Only administrators can approve meetings.' }],
                icon: 'fa-lock',
            });
            return;
        }

        const meeting = store.findMeeting(id);
        if (!meeting) {
            return;
        }

        const confirmed = window.confirm(
            `Approve ${meeting.id} — ${meeting.title}? The meeting will be marked Approved.`,
        );
        if (!confirmed) {
            return;
        }

        try {
            await store.approveMeeting(id);
            closeModal();
            render();
            notifier.show({
                segments: [
                    { text: 'Meeting approved: ' },
                    { text: id, strong: true },
                ],
                icon: 'fa-circle-check',
            });
        } catch (error) {
            notifyError(error);
        }
    }

    async function unapproveMeeting(id) {
        if (!config.can_approve) {
            notifier.show({
                segments: [{ text: 'Only administrators can change meeting approval.' }],
                icon: 'fa-lock',
            });
            return;
        }

        const meeting = store.findMeeting(id);
        if (!meeting) {
            return;
        }

        const confirmed = window.confirm(
            `Undo approval for ${meeting.id} — ${meeting.title}? The meeting will be returned to For Approval.`,
        );
        if (!confirmed) {
            return;
        }

        try {
            await store.unapproveMeeting(id);
            closeModal();
            render();
            notifier.show({
                segments: [
                    { text: 'Approval removed: ' },
                    { text: id, strong: true },
                    { text: ' is now For Approval.' },
                ],
                icon: 'fa-rotate-left',
            });
        } catch (error) {
            notifyError(error);
        }
    }

    function exportCsv() {
        const header = [
            'Action ID',
            'Meeting ID',
            'Action Item',
            'Expected Output',
            'Responsible',
            'Unit',
            'Due Date',
            'Status',
            'Progress',
            'Priority',
            'Evidence',
            'Latest Update',
        ];
        const rows = store.actions.map((action) => [
            action.id,
            action.meeting,
            action.task,
            action.output,
            action.owner,
            action.unit,
            action.due,
            action.status,
            action.progress,
            action.priority,
            action.evidence,
            action.update,
        ]);
        const csv = [header, ...rows]
            .map((row) =>
                row
                    .map((cell) => `"${String(cell ?? '').replace(/"/g, '""')}"`)
                    .join(','),
            )
            .join('\n');

        downloadFile(csv, 'rtc_meet_action_register.csv', 'text/csv');
        notifier.show({
            segments: [{ text: 'Action register exported.' }],
            icon: 'fa-file-csv',
        });
    }

    function exportJson() {
        downloadFile(
            store.exportJSON(),
            'rtc_meet_data_backup.json',
            'application/json',
        );
        notifier.show({
            segments: [{ text: 'RTC-MEET backup exported.' }],
            icon: 'fa-file-export',
        });
    }

    function openMinutes(url) {
        const value = String(url || '').trim();
        if (!value) {
            notifier.show({
                segments: [{ text: 'No minutes link is available for this meeting.' }],
                icon: 'fa-triangle-exclamation',
            });
            return;
        }

        let parsed;
        try {
            parsed = new URL(value);
        } catch {
            notifier.show({
                segments: [{ text: 'The minutes link is not a valid URL.' }],
                icon: 'fa-triangle-exclamation',
            });
            return;
        }

        if (!['http:', 'https:'].includes(parsed.protocol)) {
            notifier.show({
                segments: [{ text: 'The minutes link must start with http or https.' }],
                icon: 'fa-triangle-exclamation',
            });
            return;
        }

        window.open(parsed.href, '_blank', 'noopener');
    }

    root.addEventListener('click', (event) => {
        const tab = event.target.closest('[data-rtc-tab]');
        if (tab) {
            event.preventDefault();
            setPage(tab.dataset.rtcTab);
            return;
        }

        const detailTab = event.target.closest('[data-rtc-detail-tab]');
        if (detailTab) {
            showDetailTab(detailTab);
            return;
        }

        const trigger = event.target.closest('[data-rtc-action]');
        if (!trigger) {
            return;
        }

        switch (trigger.dataset.rtcAction) {
            case 'modal-close':
                closeModal();
                break;
            case 'form-next': {
                const form = trigger.closest('[data-rtc-stepper]');
                if (form && validateFormStep(form)) {
                    setFormStep(form, currentFormStep(form) + 1);
                }
                break;
            }
            case 'form-prev': {
                const form = trigger.closest('[data-rtc-stepper]');
                if (form) {
                    setFormStep(form, currentFormStep(form) - 1);
                }
                break;
            }
            case 'meeting-new':
                openMeetingForm();
                break;
            case 'meeting-view':
                openMeetingDetail(trigger.dataset.id);
                break;
            case 'meeting-edit':
                openMeetingEdit(trigger.dataset.id);
                break;
            case 'meeting-delete':
                deleteMeeting(trigger.dataset.id);
                break;
            case 'meeting-approve':
                approveMeeting(trigger.dataset.id);
                break;
            case 'meeting-unapprove':
                unapproveMeeting(trigger.dataset.id);
                break;
            case 'action-new':
                openActionForm(trigger.dataset.meeting || '');
                break;
            case 'action-update':
                openActionUpdate(trigger.dataset.id);
                break;
            case 'action-delete':
                deleteAction(trigger.dataset.id);
                break;
            case 'export-csv':
                exportCsv();
                break;
            case 'export-json':
                exportJson();
                break;
            case 'open-minutes':
                openMinutes(trigger.dataset.url);
                break;
            default:
                break;
        }
    });

    root.addEventListener('input', (event) => {
        const filter = event.target.closest('[data-rtc-filter]');
        if (filter && filter.tagName !== 'SELECT') {
            applyFilter(filter);
        }
    });

    root.addEventListener('change', (event) => {
        const filter = event.target.closest('[data-rtc-filter]');
        if (filter && filter.tagName === 'SELECT') {
            applyFilter(filter);
        }
    });

    root.addEventListener('submit', (event) => {
        const form = event.target.closest('[data-rtc-form]');
        if (!form) {
            return;
        }

        event.preventDefault();

        if (form.matches('[data-rtc-stepper]')) {
            const total = stepperElements(form).total;
            const step = currentFormStep(form);
            if (step < total) {
                if (validateFormStep(form)) {
                    setFormStep(form, step + 1);
                }
                return;
            }

            for (let index = 1; index <= total; index += 1) {
                const section = select(`[data-rtc-step="${index}"]`, form);
                const invalid = section
                    ? Array.from(selectAll('input, select, textarea', section)).find((field) => !field.checkValidity())
                    : null;
                if (invalid) {
                    setFormStep(form, index);
                    invalid.reportValidity();
                    invalid.focus({ preventScroll: true });
                    return;
                }
            }
        }

        const formData = new FormData(form);

        switch (form.dataset.rtcForm) {
            case 'meeting':
                createMeeting(formData);
                break;
            case 'meeting-edit':
                saveMeetingEdit(form.dataset.rtcMeetingId, formData);
                break;
            case 'action':
                createAction(formData);
                break;
            case 'action-update':
                saveActionProgress(form.dataset.id, formData);
                break;
            default:
                break;
        }
    });

    root.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && modal && !modal.hidden) {
            closeModal();
        }
    });

    return {
        start() {
            new BokehField({
                container: select('[data-bokeh]', root),
                initialCount: 16,
                spawnInterval: 3200,
            }).start();

            new Parallax({
                range: 14,
                layers: [{ element: select('.backdrop-grid', root), factor: 1.2 }],
            }).start();

            new AccountMenu({ menu: select('[data-account-menu]', root) }).start();

            state.page = pageFromHash();
            render();

            console.log('RTC-MEET workspace loaded successfully.');
            return this;
        },
    };
}
