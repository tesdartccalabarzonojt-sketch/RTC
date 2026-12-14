import { escapeHtml, formatDate, statusPill } from './helpers.js';

function typeOptions(types) {
    return types
        .map((type) => `<option value="${escapeHtml(type)}">${escapeHtml(type)}</option>`)
        .join('');
}

export function meetingFormMarkup(config) {
    return `
        <form class="rtc-form" data-rtc-form="meeting">
            <div class="rtc-form-grid">
                <div class="rtc-field rtc-field--full">
                    <label for="rtc-meeting-title">Meeting title *</label>
                    <input id="rtc-meeting-title" class="rtc-input" name="title" required>
                </div>
                <div class="rtc-field">
                    <label for="rtc-meeting-type">Meeting type *</label>
                    <select id="rtc-meeting-type" class="rtc-select" name="type" required>${typeOptions(config.meeting_types)}</select>
                </div>
                <div class="rtc-field">
                    <label for="rtc-meeting-date">Date *</label>
                    <input id="rtc-meeting-date" class="rtc-input" type="date" name="date" value="${escapeHtml(config.today)}" required>
                </div>
                <div class="rtc-field">
                    <label for="rtc-meeting-start">Start time</label>
                    <input id="rtc-meeting-start" class="rtc-input" type="time" name="start">
                </div>
                <div class="rtc-field">
                    <label for="rtc-meeting-end">End time</label>
                    <input id="rtc-meeting-end" class="rtc-input" type="time" name="end">
                </div>
                <div class="rtc-field">
                    <label for="rtc-meeting-venue">Venue / platform</label>
                    <input id="rtc-meeting-venue" class="rtc-input" name="venue">
                </div>
                <div class="rtc-field">
                    <label for="rtc-meeting-unit">Convening office / unit *</label>
                    <input id="rtc-meeting-unit" class="rtc-input" name="unit" required>
                </div>
                <div class="rtc-field">
                    <label for="rtc-meeting-chair">Presiding officer</label>
                    <input id="rtc-meeting-chair" class="rtc-input" name="chair">
                </div>
                <div class="rtc-field">
                    <label for="rtc-meeting-secretariat">Secretariat</label>
                    <input id="rtc-meeting-secretariat" class="rtc-input" name="secretariat">
                </div>
                <div class="rtc-field rtc-field--full">
                    <label for="rtc-meeting-purpose">Meeting purpose</label>
                    <textarea id="rtc-meeting-purpose" class="rtc-textarea" name="purpose"></textarea>
                </div>
                <div class="rtc-field rtc-field--full">
                    <label for="rtc-meeting-minutes">Link to approved minutes (SharePoint URL)</label>
                    <input id="rtc-meeting-minutes" class="rtc-input" name="minutes" type="url" placeholder="https://…">
                </div>
                <div class="rtc-field">
                    <label for="rtc-meeting-attendees">Number of attendees</label>
                    <input id="rtc-meeting-attendees" class="rtc-input" name="attendees" type="number" min="0" value="0">
                </div>
            </div>
            <p class="rtc-form-note">The meeting is saved as <strong>For Approval</strong>. An administrator reviews the record and marks it approved.</p>
            <div class="rtc-form-actions">
                <button type="button" class="rtc-btn" data-rtc-action="modal-close">Cancel</button>
                <button type="submit" class="rtc-btn rtc-btn--primary">Save meeting</button>
            </div>
        </form>`;
}

export function actionFormMarkup(store) {
    const meetingOptions = store.meetings.length
        ? store.meetings
              .map(
                  (meeting) =>
                      `<option value="${escapeHtml(meeting.id)}">${escapeHtml(meeting.id)} — ${escapeHtml(meeting.title)}</option>`,
              )
              .join('')
        : '<option value="" disabled>No meeting records available</option>';

    return `
        <form class="rtc-form" data-rtc-form="action">
            <div class="rtc-form-grid">
                <div class="rtc-field rtc-field--full">
                    <label for="rtc-action-meeting">Source meeting *</label>
                    <select id="rtc-action-meeting" class="rtc-select" name="meeting" required>${meetingOptions}</select>
                </div>
                <div class="rtc-field rtc-field--full">
                    <label for="rtc-action-task">Action item *</label>
                    <textarea id="rtc-action-task" class="rtc-textarea" name="task" required></textarea>
                </div>
                <div class="rtc-field rtc-field--full">
                    <label for="rtc-action-output">Expected output</label>
                    <input id="rtc-action-output" class="rtc-input" name="output">
                </div>
                <div class="rtc-field">
                    <label for="rtc-action-owner">Responsible person / office *</label>
                    <input id="rtc-action-owner" class="rtc-input" name="owner" required>
                </div>
                <div class="rtc-field">
                    <label for="rtc-action-unit">Responsible unit</label>
                    <input id="rtc-action-unit" class="rtc-input" name="unit">
                </div>
                <div class="rtc-field">
                    <label for="rtc-action-due">Target completion date *</label>
                    <input id="rtc-action-due" class="rtc-input" type="date" name="due" required>
                </div>
                <div class="rtc-field">
                    <label for="rtc-action-priority">Priority</label>
                    <select id="rtc-action-priority" class="rtc-select" name="priority">
                        <option>Medium</option>
                        <option>High</option>
                        <option>Low</option>
                    </select>
                </div>
            </div>
            <div class="rtc-form-actions">
                <button type="button" class="rtc-btn" data-rtc-action="modal-close">Cancel</button>
                <button type="submit" class="rtc-btn rtc-btn--primary">Create action item</button>
            </div>
        </form>`;
}

export function meetingDetailMarkup(store, meeting, config) {
    const actions = store.actionsForMeeting(meeting.id);

    const agenda = (meeting.agenda || []).length
        ? meeting.agenda
              .map(
                  (item, index) => `
                <div class="rtc-notice">
                    <span class="rtc-notice__dot" style="background: var(--royal-500);" aria-hidden="true"></span>
                    <div class="rtc-notice__body">
                        <span class="rtc-notice__title">${index + 1}. ${escapeHtml(item.title)}</span>
                        <span class="rtc-notice__meta">${escapeHtml(item.discussion)}</span>
                    </div>
                </div>`,
              )
              .join('')
        : '<p class="rtc-panel__note">No agenda items entered for this record.</p>';

    const agreements = (meeting.agreements || []).length
        ? meeting.agreements
              .map(
                  (agreement) => `
                <div class="rtc-notice">
                    <span class="rtc-notice__dot" style="background: var(--royal-500);" aria-hidden="true"></span>
                    <div class="rtc-notice__body">
                        <span class="rtc-notice__title">${escapeHtml(agreement.title)}</span>
                        <span class="rtc-notice__meta">Responsible: ${escapeHtml(agreement.owner)} · Due: ${formatDate(agreement.due)} · ${escapeHtml(agreement.status)}</span>
                    </div>
                </div>`,
              )
              .join('')
        : '<p class="rtc-panel__note">No agreement records.</p>';

    const linkedActions = actions.length
        ? actions
              .map(
                  (action) => `
                <div class="rtc-notice">
                    <div class="rtc-notice__body" style="flex: 1;">
                        <span class="rtc-notice__title">${escapeHtml(action.task)}</span>
                        <span class="rtc-notice__meta">${escapeHtml(action.owner)} · Due ${formatDate(action.due)} · ${Number(action.progress) || 0}%</span>
                    </div>
                    ${statusPill(action.status)}
                </div>`,
              )
              .join('')
        : '<p class="rtc-panel__note">No action items linked.</p>';

    const minutes = meeting.minutes
        ? `<a class="rtc-link" href="${escapeHtml(meeting.minutes)}" target="_blank" rel="noopener">Open approved minutes <i class="fas fa-arrow-up-right-from-square" aria-hidden="true"></i></a>`
        : 'No approved minutes link recorded';

    const approver = meeting.approved_by
        ? `<div class="rtc-kv">
                <small>Approved by</small>
                <b>${escapeHtml(meeting.approved_by)}${meeting.approved_at ? ` · ${formatDate(meeting.approved_at)}` : ''}</b>
            </div>`
        : '';

    const approveButton =
        config.can_approve && meeting.approval !== 'Approved'
            ? `<button type="button" class="rtc-btn rtc-btn--primary" data-rtc-action="meeting-approve" data-id="${escapeHtml(meeting.id)}"><i class="fas fa-circle-check" aria-hidden="true"></i>Approve meeting</button>`
            : '';

    return `
        <div class="rtc-detail">
            <div class="rtc-detail__head">
                <div>
                    <span class="rtc-table__primary">${escapeHtml(meeting.id)}</span>
                    <span class="rtc-detail__meta">${formatDate(meeting.date)} · ${escapeHtml(meeting.type)}</span>
                </div>
                ${statusPill(meeting.approval || 'Draft')}
            </div>
            <div class="rtc-kv-grid">
                <div class="rtc-kv">
                    <small>Convening unit</small>
                    <b>${escapeHtml(meeting.unit)}</b>
                </div>
                <div class="rtc-kv">
                    <small>Presiding officer</small>
                    <b>${escapeHtml(meeting.chair || '—')}</b>
                </div>
                <div class="rtc-kv">
                    <small>Venue</small>
                    <b>${escapeHtml(meeting.venue || '—')}</b>
                </div>
                <div class="rtc-kv">
                    <small>Attendees</small>
                    <b>${Number(meeting.attendees) || 0}</b>
                </div>
            </div>
            <div class="rtc-kv">
                <small>Meeting purpose</small>
                <b>${escapeHtml(meeting.purpose || '—')}</b>
            </div>
            ${approver}
            <div class="rtc-detail-tabs" role="tablist" aria-label="Meeting details">
                <button type="button" class="rtc-detail-tab is-active" role="tab" aria-selected="true" data-rtc-detail-tab="agenda">Agenda &amp; discussion</button>
                <button type="button" class="rtc-detail-tab" role="tab" aria-selected="false" data-rtc-detail-tab="agreements">Agreements</button>
                <button type="button" class="rtc-detail-tab" role="tab" aria-selected="false" data-rtc-detail-tab="actions">Action items</button>
            </div>
            <div class="rtc-notice-list rtc-detail-pane" data-rtc-pane="agenda" role="tabpanel">${agenda}</div>
            <div class="rtc-notice-list rtc-detail-pane" data-rtc-pane="agreements" role="tabpanel" hidden>${agreements}</div>
            <div class="rtc-notice-list rtc-detail-pane" data-rtc-pane="actions" role="tabpanel" hidden>${linkedActions}</div>
            <div class="rtc-kv">
                <small>Approved minutes document</small>
                <b>${minutes}</b>
            </div>
            <div class="rtc-form-actions">
                ${approveButton}
                <button type="button" class="rtc-btn" data-rtc-action="modal-close">Close</button>
            </div>
        </div>`;
}

export function actionUpdateMarkup(action, config) {
    const statusOptions = config.action_statuses.map(
        (status) =>
            `<option value="${escapeHtml(status)}"${action.status === status ? ' selected' : ''}>${escapeHtml(status)}</option>`,
    ).join('');

    return `
        <form class="rtc-form" data-rtc-form="action-update" data-id="${escapeHtml(action.id)}">
            <div class="rtc-kv">
                <small>Action item</small>
                <b>${escapeHtml(action.task)}</b>
            </div>
            <div class="rtc-form-grid">
                <div class="rtc-field">
                    <label for="rtc-update-progress">Progress (%) *</label>
                    <input id="rtc-update-progress" class="rtc-input" type="number" name="progress" min="0" max="100" value="${Number(action.progress) || 0}" required>
                </div>
                <div class="rtc-field">
                    <label for="rtc-update-status">Reported status *</label>
                    <select id="rtc-update-status" class="rtc-select" name="status">${statusOptions}</select>
                </div>
                <div class="rtc-field rtc-field--full">
                    <label for="rtc-update-note">Accomplishment update *</label>
                    <textarea id="rtc-update-note" class="rtc-textarea" name="update" required>${escapeHtml(action.update || '')}</textarea>
                </div>
                <div class="rtc-field rtc-field--full">
                    <label for="rtc-update-evidence">Evidence / means of verification link</label>
                    <input id="rtc-update-evidence" class="rtc-input" type="url" name="evidence" value="${escapeHtml(action.evidence || '')}" placeholder="SharePoint link to output or evidence">
                </div>
            </div>
            <p class="rtc-form-note">A reported 100% completion remains subject to verification by the designated evaluator before formal closure. Assigned to ${escapeHtml(action.owner)} · Due ${formatDate(action.due)}.</p>
            <div class="rtc-form-actions">
                <button type="button" class="rtc-btn" data-rtc-action="modal-close">Cancel</button>
                <button type="submit" class="rtc-btn rtc-btn--primary">Submit update</button>
            </div>
        </form>`;
}
