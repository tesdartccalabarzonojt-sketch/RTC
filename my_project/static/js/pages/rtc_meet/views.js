import {
    escapeHtml,
    formatDate,
    isOverdue,
    statusPill,
} from './helpers.js';

function barWidth(value, total) {
    return total ? Math.max(2, Math.round((value / total) * 100)) : 0;
}

function primaryAction(config, { action, icon, label }) {
    if (config.can_register) {
        return `<button type="button" class="rtc-btn rtc-btn--primary" data-rtc-action="${escapeHtml(action)}"><i class="fas ${escapeHtml(icon)}" aria-hidden="true"></i>${escapeHtml(label)}</button>`;
    }

    if (!config.authenticated) {
        return `<a class="rtc-btn rtc-btn--primary" href="${escapeHtml(config.login_url)}"><i class="fas fa-right-to-bracket" aria-hidden="true"></i>Log in to register</a>`;
    }

    return '';
}

function headingMarkup({ eyebrow, title, subtitle, actions = '' }) {
    return `
        <div class="rtc-meet-heading">
            <div>
                <p class="rtc-meet-heading__eyebrow">${escapeHtml(eyebrow)}</p>
                <h2 class="rtc-meet-heading__title">${escapeHtml(title)}</h2>
                <p class="rtc-meet-heading__sub">${escapeHtml(subtitle)}</p>
            </div>
            ${actions ? `<div class="rtc-meet-heading__actions">${actions}</div>` : ''}
        </div>`;
}

function minutesCell(minutes) {
    if (!minutes) {
        return '<span class="rtc-muted">No minutes link</span>';
    }

    return `<button type="button" class="rtc-link rtc-link--button" data-rtc-action="open-minutes" data-url="${escapeHtml(minutes)}">Open minutes <i class="fas fa-arrow-up-right-from-square" aria-hidden="true"></i></button>`;
}

export function filterMeetings(store, { search = '', type = '', year = '' } = {}) {
    const query = search.trim().toLowerCase();
    return store.meetings.filter((meeting) => {
        const haystack = `${meeting.title} ${meeting.id} ${meeting.unit}`.toLowerCase();
        const matchesSearch = !query || haystack.includes(query);
        const matchesType = !type || meeting.type === type;
        const matchesYear = !year || String(meeting.date).startsWith(year);
        return matchesSearch && matchesType && matchesYear;
    });
}

export function meetingTableMarkup(meetings) {
    if (!meetings.length) {
        return '<div class="rtc-empty">No meeting records found.</div>';
    }

    const rows = meetings
        .map(
            (meeting) => `
            <tr>
                <td>
                    <span class="rtc-table__primary">${escapeHtml(meeting.id)}</span>
                    <span class="rtc-table__sub">${formatDate(meeting.date)}</span>
                </td>
                <td>
                    <button type="button" class="rtc-link" data-rtc-action="meeting-view" data-id="${escapeHtml(meeting.id)}">${escapeHtml(meeting.title)}</button>
                </td>
                <td>
                    <span class="rtc-table__primary">${escapeHtml(meeting.type)}</span>
                    <span class="rtc-table__sub">${escapeHtml(meeting.unit)}</span>
                </td>
                <td class="rtc-table__cell--center">${Number(meeting.attendees) || 0}</td>
                <td>${minutesCell(meeting.minutes)}</td>
                <td>${statusPill(meeting.approval || 'Draft')}</td>
                <td class="rtc-table__cell--actions">
                    <button type="button" class="rtc-btn rtc-btn--small" data-rtc-action="meeting-view" data-id="${escapeHtml(meeting.id)}">View</button>
                </td>
            </tr>`,
        )
        .join('');

    return `
        <div class="rtc-table-wrap">
            <table class="rtc-table">
                <thead>
                    <tr>
                        <th scope="col">Meeting ID / Date</th>
                        <th scope="col">Meeting title</th>
                        <th scope="col">Type / Unit</th>
                        <th scope="col">Attendees</th>
                        <th scope="col">Minutes</th>
                        <th scope="col">Approval</th>
                        <th scope="col"><span class="rtc-hidden">Actions</span></th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>`;
}

export function filterActions(store, { status = 'All', search = '' } = {}) {
    const query = search.trim().toLowerCase();
    return store.actions.filter((action) => {
        const haystack = `${action.task} ${action.owner} ${action.unit} ${action.id}`.toLowerCase();
        const matchesStatus = status === 'All' || action.status === status;
        const matchesSearch = !query || haystack.includes(query);
        return matchesStatus && matchesSearch;
    });
}

export function actionTableMarkup(actions, config) {
    if (!actions.length) {
        return '<div class="rtc-empty">No action items found.</div>';
    }

    const rows = actions
        .map(
            (action) => `
            <tr>
                <td>
                    <span class="rtc-table__primary">${escapeHtml(action.id)}</span>
                    <span class="rtc-table__sub">${escapeHtml(action.meeting)}</span>
                </td>
                <td>
                    <span class="rtc-table__primary">${escapeHtml(action.task)}</span>
                    <span class="rtc-table__sub">${escapeHtml(action.output)}</span>
                </td>
                <td>
                    <span class="rtc-table__primary">${escapeHtml(action.owner)}</span>
                    <span class="rtc-table__sub">${escapeHtml(action.unit)}</span>
                </td>
                <td>${formatDate(action.due)}</td>
                <td>
                    <div class="rtc-progress">
                        <span class="rtc-progress__value">${Number(action.progress) || 0}%</span>
                        <span class="rtc-progress__track" aria-hidden="true">
                            <span class="rtc-progress__fill" style="width: ${Number(action.progress) || 0}%;"></span>
                        </span>
                    </div>
                </td>
                <td>${statusPill(action.status)}</td>
                <td>
                    ${
                        config.can_register || config.can_delete
                            ? `<div class="rtc-inline-actions">
                                ${config.can_register ? `<button type="button" class="rtc-btn rtc-btn--small" data-rtc-action="action-update" data-id="${escapeHtml(action.id)}">Update</button>` : ''}
                                ${config.can_delete ? `<button type="button" class="rtc-btn rtc-btn--small rtc-btn--danger" data-rtc-action="action-delete" data-id="${escapeHtml(action.id)}">Remove</button>` : ''}
                            </div>`
                            : '<span class="rtc-muted">Read-only</span>'
                    }
                </td>
            </tr>`,
        )
        .join('');

    return `
        <div class="rtc-table-wrap">
            <table class="rtc-table">
                <thead>
                    <tr>
                        <th scope="col">Action ID</th>
                        <th scope="col">Action / Expected output</th>
                        <th scope="col">Responsible person / unit</th>
                        <th scope="col">Due date</th>
                        <th scope="col">Progress</th>
                        <th scope="col">Status</th>
                        <th scope="col"><span class="rtc-hidden">Actions</span></th>
                    </tr>
                </thead>
                <tbody>${rows}</tbody>
            </table>
        </div>`;
}

function statusRows(actions) {
    const count = (status) => actions.filter((action) => action.status === status).length;
    return [
        { label: 'Completed', value: count('Completed'), tone: 'done', icon: 'fa-circle-check' },
        { label: 'Ongoing', value: count('Ongoing'), tone: 'active', icon: 'fa-spinner' },
        { label: 'Not Started', value: count('Not Started'), tone: 'idle', icon: 'fa-clock' },
        { label: 'Delayed', value: count('Delayed'), tone: 'late', icon: 'fa-triangle-exclamation' },
    ];
}

export function dashboardView(store, config) {
    const meetings = store.meetings;
    const actions = store.actions;
    const totalActions = actions.length;
    const completed = actions.filter((action) => action.status === 'Completed').length;
    const delayed = actions.filter(
        (action) => action.status === 'Delayed' || isOverdue(action),
    ).length;
    const pendingMeetings = meetings.filter((meeting) => meeting.approval === 'For Approval');
    const recentMeetings = meetings
        .slice()
        .sort((left, right) => String(right.date).localeCompare(String(left.date)))
        .slice(0, 5);

    const metrics = [
        {
            label: 'Meetings recorded',
            value: meetings.length,
            foot: 'Across all meeting categories',
            icon: 'fa-calendar-days',
            tone: 'rtc-metric--blue',
        },
        {
            label: 'Action items',
            value: totalActions,
            foot: 'Commitments generated from meetings',
            icon: 'fa-list-check',
            tone: 'rtc-metric--indigo',
        },
        {
            label: 'Completed actions',
            value: completed,
            foot: `${totalActions ? Math.round((completed / totalActions) * 100) : 0}% of recorded actions`,
            icon: 'fa-circle-check',
            tone: 'rtc-metric--green',
        },
        {
            label: 'Delayed / overdue',
            value: delayed,
            foot: 'Require follow-up or intervention',
            icon: 'fa-triangle-exclamation',
            tone: delayed > 0 ? 'rtc-metric--danger is-alert' : 'rtc-metric--danger',
        },
    ]
        .map(
            (metric, index) => `
            <article class="rtc-metric ${metric.tone}" style="animation-delay: ${index * 60}ms;">
                <div class="rtc-metric__top">
                    <span class="rtc-metric__icon" aria-hidden="true">
                        <i class="fas ${metric.icon}"></i>
                    </span>
                    <span class="rtc-metric__label">${escapeHtml(metric.label)}</span>
                </div>
                <div class="rtc-metric__body">
                    <strong class="rtc-metric__value">${metric.value}</strong>
                    <span class="rtc-metric__foot">${escapeHtml(metric.foot)}</span>
                </div>
                <span class="rtc-metric__glow" aria-hidden="true"></span>
            </article>`,
        )
        .join('');

    const bars = statusRows(actions)
        .map((row) => {
            const percent = totalActions ? Math.round((row.value / totalActions) * 100) : 0;
            const width = row.value > 0 ? barWidth(row.value, totalActions) : 0;
            return `
            <div class="rtc-status-row rtc-status-row--${row.tone}">
                <div class="rtc-status-row__main">
                    <span class="rtc-status-row__label">
                        <span class="rtc-status-row__icon" aria-hidden="true"><i class="fas ${row.icon}"></i></span>
                        <span class="rtc-status-row__name">${escapeHtml(row.label)}</span>
                    </span>
                    <span class="rtc-status-row__meta">
                        <strong class="rtc-status-row__value">${row.value}</strong>
                        <span class="rtc-status-row__percent">${percent}%</span>
                    </span>
                </div>
                <div class="rtc-status-row__track" aria-hidden="true">
                    <span class="rtc-status-row__fill" style="width: ${width}%;"></span>
                </div>
            </div>`;
        })
        .join('');

    const attentionMarkup = pendingMeetings.length
        ? pendingMeetings
              .slice(0, 5)
              .map(
                  (meeting) => `
                <div class="rtc-notice">
                    <span class="rtc-notice__dot rtc-notice__dot--amber" aria-hidden="true"></span>
                    <div class="rtc-notice__body">
                        <span class="rtc-notice__title">${escapeHtml(meeting.title)}</span>
                        <span class="rtc-notice__meta">${escapeHtml(meeting.id)} · ${formatDate(meeting.date)} · For Approval</span>
                    </div>
                </div>`,
              )
              .join('')
        : '<div class="rtc-empty">No meetings waiting for approval.</div>';

    return `
        ${headingMarkup({
            eyebrow: 'Overview',
            title: 'Dashboard',
            subtitle: 'Institutional meeting overview and commitment monitoring.',
            actions: primaryAction(config, {
                action: 'meeting-new',
                icon: 'fa-plus',
                label: 'Register meeting',
            }),
        })}
        <div class="rtc-metrics">${metrics}</div>
        <div class="rtc-grid">
            <article class="rtc-panel">
                <div class="rtc-panel__head">
                    <h3 class="rtc-panel__title">Action item status</h3>
                    <span class="rtc-panel__hint">${totalActions} total</span>
                </div>
                <div class="rtc-bars">${bars}</div>
                <p class="rtc-panel__note">Progress is based on action-item status, not meeting count.</p>
            </article>
            <article class="rtc-panel">
                <div class="rtc-panel__head">
                    <h3 class="rtc-panel__title">Attention required</h3>
                    <span class="rtc-panel__hint">${pendingMeetings.length} for approval</span>
                </div>
                <div class="rtc-notice-list">${attentionMarkup}</div>
            </article>
        </div>
        <article class="rtc-panel">
            <div class="rtc-panel__head">
                <h3 class="rtc-panel__title">Recently recorded meetings</h3>
                <button type="button" class="rtc-btn rtc-btn--small" data-rtc-tab="meetings">Open registry</button>
            </div>
            ${meetingTableMarkup(recentMeetings)}
        </article>`;
}

export function meetingsView(store, filters, config) {
    const typeOptions = config.meeting_types.map(
        (type) =>
            `<option value="${escapeHtml(type)}"${filters.type === type ? ' selected' : ''}>${escapeHtml(type)}</option>`,
    ).join('');
    const years = [...new Set(store.meetings.map((meeting) => String(meeting.date).slice(0, 4)))]
        .filter(Boolean)
        .sort()
        .map(
            (year) =>
                `<option value="${escapeHtml(year)}"${filters.year === year ? ' selected' : ''}>${escapeHtml(year)}</option>`,
        )
        .join('');

    return `
        ${headingMarkup({
            eyebrow: 'Register',
            title: 'Meeting Registry',
            subtitle: 'Central register of formal meetings conducted by RTC-CALABARZON.',
            actions: primaryAction(config, {
                action: 'meeting-new',
                icon: 'fa-plus',
                label: 'Register meeting',
            }),
        })}
        <div class="rtc-toolbar">
            <div class="rtc-toolbar__search">
                <label class="rtc-hidden" for="rtc-meeting-search">Search meetings</label>
                <input id="rtc-meeting-search" class="rtc-input" type="search" placeholder="Search meeting title, ID, unit…" value="${escapeHtml(filters.search)}" data-rtc-filter="meeting-search">
            </div>
            <div class="rtc-toolbar__select">
                <label class="rtc-hidden" for="rtc-meeting-type">Meeting type</label>
                <select id="rtc-meeting-type" class="rtc-select" data-rtc-filter="meeting-type">
                    <option value="">All meeting types</option>
                    ${typeOptions}
                </select>
            </div>
            <div class="rtc-toolbar__select">
                <label class="rtc-hidden" for="rtc-meeting-year">Year</label>
                <select id="rtc-meeting-year" class="rtc-select" data-rtc-filter="meeting-year">
                    <option value="">All years</option>
                    ${years}
                </select>
            </div>
        </div>
        <div data-rtc-meeting-table>${meetingTableMarkup(filterMeetings(store, filters))}</div>`;
}

export function actionsView(store, filters, config) {
    const options = ['All', ...config.action_statuses]
        .map(
            (status) =>
                `<option value="${escapeHtml(status)}"${filters.status === status ? ' selected' : ''}>${escapeHtml(status === 'All' ? 'All statuses' : status)}</option>`,
        )
        .join('');

    return `
        ${headingMarkup({
            eyebrow: 'Commitments',
            title: 'Action Tracker',
            subtitle: 'Assigned personnel report progress; authorized evaluators verify closure.',
            actions: primaryAction(config, {
                action: 'action-new',
                icon: 'fa-plus',
                label: 'Add action item',
            }),
        })}
        <div class="rtc-toolbar">
            <div class="rtc-toolbar__select">
                <label class="rtc-hidden" for="rtc-action-status">Status</label>
                <select id="rtc-action-status" class="rtc-select" data-rtc-filter="action-status">${options}</select>
            </div>
            <div class="rtc-toolbar__search">
                <label class="rtc-hidden" for="rtc-action-search">Search actions</label>
                <input id="rtc-action-search" class="rtc-input" type="search" placeholder="Search action, owner, unit…" value="${escapeHtml(filters.search)}" data-rtc-filter="action-search">
            </div>
        </div>
        <div data-rtc-action-table>${actionTableMarkup(filterActions(store, filters), config)}</div>`;
}

export function reportsView(store, config) {
    const meetings = store.meetings;
    const actions = store.actions;
    const totalMeetings = meetings.length;
    const totalActions = actions.length;
    const completionRate = totalActions
        ? Math.round((actions.filter((action) => action.status === 'Completed').length / totalActions) * 100)
        : 0;
    const openHighPriority = actions.filter(
        (action) => action.priority === 'High' && action.status !== 'Completed',
    ).length;

    const byType = new Map();
    meetings.forEach((meeting) => {
        byType.set(meeting.type, (byType.get(meeting.type) || 0) + 1);
    });

    const typeBars = [...byType.entries()]
        .map(([type, value]) => {
            const percent = totalMeetings ? Math.round((value / totalMeetings) * 100) : 0;
            const width = value > 0 ? barWidth(value, totalMeetings) : 0;
            return `
            <div class="rtc-status-row rtc-status-row--type">
                <div class="rtc-status-row__main">
                    <span class="rtc-status-row__label">
                        <span class="rtc-status-row__icon" aria-hidden="true"><i class="fas fa-layer-group"></i></span>
                        <span class="rtc-status-row__name">${escapeHtml(type)}</span>
                    </span>
                    <span class="rtc-status-row__meta">
                        <strong class="rtc-status-row__value">${value}</strong>
                        <span class="rtc-status-row__percent">${percent}%</span>
                    </span>
                </div>
                <div class="rtc-status-row__track" aria-hidden="true">
                    <span class="rtc-status-row__fill" style="width: ${width}%;"></span>
                </div>
            </div>`;
        })
        .join('');

    const summary = config.action_statuses.map((status) => {
        const count = actions.filter((action) => action.status === status).length;
        return `
        <div class="rtc-summary-row">
            <div class="rtc-summary-row__status">${statusPill(status)}</div>
            <div class="rtc-summary-row__value">
                <strong>${count}</strong>
                <span>action item${count === 1 ? '' : 's'}</span>
            </div>
        </div>`;
    }).join('');

    const indicators = [
        {
            icon: 'fa-circle-check',
            label: 'Minutes approved',
            value: `${meetings.filter((meeting) => meeting.approval === 'Approved').length} / ${totalMeetings}`,
            tone: '',
        },
        {
            icon: 'fa-link',
            label: 'Meetings with minutes link',
            value: `${meetings.filter((meeting) => meeting.minutes).length} / ${totalMeetings}`,
            tone: '',
        },
        {
            icon: 'fa-chart-line',
            label: 'Action completion rate',
            value: `${completionRate}%`,
            tone: completionRate > 0 ? 'is-good' : '',
        },
        {
            icon: 'fa-flag',
            label: 'High-priority open actions',
            value: String(openHighPriority),
            tone: openHighPriority > 0 ? 'is-alert' : '',
        },
    ];

    const indicatorMarkup = indicators
        .map(
            (item) => `
            <div class="rtc-kpi ${item.tone}">
                <span class="rtc-kpi__icon" aria-hidden="true"><i class="fas ${item.icon}"></i></span>
                <div class="rtc-kpi__body">
                    <small class="rtc-kpi__label">${escapeHtml(item.label)}</small>
                    <strong class="rtc-kpi__value">${escapeHtml(item.value)}</strong>
                </div>
            </div>`,
        )
        .join('');

    return `
        ${headingMarkup({
            eyebrow: 'Analytics',
            title: 'Reports & Analytics',
            subtitle: 'Management summaries derived from the meeting and action registers.',
            actions: `<button type="button" class="rtc-btn" data-rtc-action="export-csv"><i class="fas fa-download" aria-hidden="true"></i>Export action register</button>`,
        })}
        <div class="rtc-grid rtc-grid--even">
            <article class="rtc-panel">
                <div class="rtc-panel__head">
                    <div>
                        <h3 class="rtc-panel__title">Meetings by type</h3>
                        <p class="rtc-panel__sub">Distribution of recorded meetings by category.</p>
                    </div>
                    <span class="rtc-panel__hint">${totalMeetings} total</span>
                </div>
                <div class="rtc-bars">${typeBars || '<div class="rtc-empty">No data.</div>'}</div>
            </article>
            <article class="rtc-panel">
                <div class="rtc-panel__head">
                    <div>
                        <h3 class="rtc-panel__title">Action implementation summary</h3>
                        <p class="rtc-panel__sub">Current status of recorded action items.</p>
                    </div>
                    <span class="rtc-panel__hint">${completionRate}% complete</span>
                </div>
                <div class="rtc-summary-list">${summary}</div>
            </article>
        </div>
        <article class="rtc-panel">
            <div class="rtc-panel__head">
                <div>
                    <h3 class="rtc-panel__title">Governance indicators</h3>
                    <p class="rtc-panel__sub">Use these measures for monthly or quarterly management review. Figures below are computed from the current records.</p>
                </div>
            </div>
            <div class="rtc-kpi-grid">${indicatorMarkup}</div>
        </article>`;
}

export function settingsView(store, config) {
    const accessLabel = config.can_approve
        ? 'Administrator'
        : config.can_register
          ? 'Staff'
          : config.authenticated
            ? 'Read-only account'
            : 'Preview (not signed in)';
    const accessDetail = config.can_approve
        ? 'You can review and approve meetings. Staff accounts register meetings and update action items.'
        : config.can_register
          ? 'You can register meetings and update action items. An administrator approves meetings.'
          : config.authenticated
            ? 'You can view records, but you cannot add or change them yet. Ask the administrator for staff access.'
            : 'You are viewing a preview. Sign in with a staff account to add or update records.';

    return `
        ${headingMarkup({
            eyebrow: 'Configuration',
            title: 'Data & Settings',
            subtitle: 'See where records are saved, what your account can do, and how meeting approval works.',
        })}
        <div class="rtc-grid rtc-grid--even">
            <article class="rtc-panel">
                <div class="rtc-panel__head">
                    <h3 class="rtc-panel__title">Where records are saved</h3>
                </div>
                <p class="rtc-panel__note">Meeting records and action items are saved in the RTC database. Signed-in staff see the same shared records.</p>
                <ul class="rtc-checklist">
                    <li class="rtc-checklist__item"><i class="fas fa-database" aria-hidden="true"></i><span><strong>Shared system record.</strong> This page does not keep a separate copy in your browser.</span></li>
                    <li class="rtc-checklist__item"><i class="fas fa-folder-open" aria-hidden="true"></i><span><strong>Files stay in SharePoint.</strong> Official minutes and evidence files are stored in the approved SharePoint library; this page keeps the record and the link.</span></li>
                </ul>
                <div class="rtc-inline-actions">
                    <button type="button" class="rtc-btn" data-rtc-action="export-csv"><i class="fas fa-file-csv" aria-hidden="true"></i>Download action list (CSV)</button>
                    <button type="button" class="rtc-btn" data-rtc-action="export-json"><i class="fas fa-file-export" aria-hidden="true"></i>Download backup (JSON)</button>
                </div>
            </article>
            <article class="rtc-panel">
                <div class="rtc-panel__head">
                    <h3 class="rtc-panel__title">Your account access</h3>
                </div>
                <div class="rtc-kv-grid">
                    <div class="rtc-kv">
                        <small>Your role</small>
                        <b>${escapeHtml(accessLabel)}</b>
                    </div>
                    <div class="rtc-kv">
                        <small>Meetings recorded</small>
                        <b>${store.meetings.length}</b>
                    </div>
                    <div class="rtc-kv">
                        <small>Action items</small>
                        <b>${store.actions.length}</b>
                    </div>
                </div>
                <p class="rtc-panel__note rtc-panel__note--strong"><i class="fas fa-circle-info" aria-hidden="true"></i>${escapeHtml(accessDetail)}</p>
            </article>
        </div>
        <div class="rtc-grid rtc-grid--even">
            <article class="rtc-panel">
                <div class="rtc-panel__head">
                    <h3 class="rtc-panel__title">Who handles each part</h3>
                    <span class="rtc-panel__hint">Standard setup</span>
                </div>
                <div class="rtc-role-list">
                    <div class="rtc-role-list__item">
                        <span class="rtc-role-list__label">Meeting minutes rule</span>
                        <span class="rtc-role-list__value">Use approved minutes only</span>
                    </div>
                    <div class="rtc-role-list__item">
                        <span class="rtc-role-list__label">Who records meetings</span>
                        <span class="rtc-role-list__value">Meeting Secretariat</span>
                    </div>
                    <div class="rtc-role-list__item">
                        <span class="rtc-role-list__label">Who updates action items</span>
                        <span class="rtc-role-list__value">Assigned personnel</span>
                    </div>
                    <div class="rtc-role-list__item">
                        <span class="rtc-role-list__label">Who checks completion</span>
                        <span class="rtc-role-list__value">Designated evaluator</span>
                    </div>
                </div>
            </article>
            <article class="rtc-panel">
                <div class="rtc-panel__head">
                    <h3 class="rtc-panel__title">How meeting approval works</h3>
                </div>
                <p class="rtc-panel__note">A meeting is not marked approved right away. It goes through a quick review first.</p>
                <ol class="rtc-steps">
                    <li class="rtc-step">
                        <span class="rtc-step__num">1</span>
                        <div class="rtc-step__body">
                            <strong>Staff records the meeting</strong>
                            <span>The Secretariat adds the meeting details and the minutes link.</span>
                        </div>
                        <span class="rtc-pill rtc-pill--amber">For Approval</span>
                    </li>
                    <li class="rtc-step">
                        <span class="rtc-step__num">2</span>
                        <div class="rtc-step__body">
                            <strong>Administrator reviews it</strong>
                            <span>The administrator checks the record and the minutes.</span>
                        </div>
                    </li>
                    <li class="rtc-step">
                        <span class="rtc-step__num rtc-step__num--done">3</span>
                        <div class="rtc-step__body">
                            <strong>Meeting is approved</strong>
                            <span>Once confirmed, the meeting status becomes Approved.</span>
                        </div>
                        <span class="rtc-pill rtc-pill--green">Approved</span>
                    </li>
                </ol>
            </article>
        </div>`;
}

