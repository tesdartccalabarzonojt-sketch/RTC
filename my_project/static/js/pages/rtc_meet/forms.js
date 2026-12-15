import { escapeHtml, formatDate, statusPill } from './helpers.js';

function typeOptions(types, { includePlaceholder = false } = {}) {
    const placeholder = includePlaceholder
        ? '<option value="" disabled selected>Select a meeting type</option>'
        : '';
    const options = types
        .map((type) => `<option value="${escapeHtml(type)}">${escapeHtml(type)}</option>`)
        .join('');

    return `${placeholder}${options}`;
}

export function meetingFormMarkup(config) {
    return `
        <form class="rtc-form" data-rtc-form="meeting" data-rtc-stepper>
            <div class="rtc-form-intro">
                <p class="rtc-form-intro__title"><i class="fas fa-pen-to-square" aria-hidden="true"></i>Register a meeting</p>
                <p class="rtc-form-intro__text">Fill this out one step at a time. Only fields marked <span class="rtc-required">*</span> are required.</p>
            </div>

            <div class="rtc-form-progress" aria-label="Form progress">
                <div class="rtc-form-progress__item is-active" data-rtc-step-indicator="1">
                    <span class="rtc-form-progress__dot">1</span>
                    <span class="rtc-form-progress__label">Details</span>
                </div>
                <span class="rtc-form-progress__line" aria-hidden="true"></span>
                <div class="rtc-form-progress__item" data-rtc-step-indicator="2">
                    <span class="rtc-form-progress__dot">2</span>
                    <span class="rtc-form-progress__label">Schedule</span>
                </div>
                <span class="rtc-form-progress__line" aria-hidden="true"></span>
                <div class="rtc-form-progress__item" data-rtc-step-indicator="3">
                    <span class="rtc-form-progress__dot">3</span>
                    <span class="rtc-form-progress__label">People</span>
                </div>
                <span class="rtc-form-progress__line" aria-hidden="true"></span>
                <div class="rtc-form-progress__item" data-rtc-step-indicator="4">
                    <span class="rtc-form-progress__dot">4</span>
                    <span class="rtc-form-progress__label">Minutes</span>
                </div>
            </div>
            <p class="rtc-form-step-count" data-rtc-step-count>Step 1 of 4</p>

            <div class="rtc-form-section rtc-form-step is-active" data-rtc-step="1">
                <div class="rtc-form-section__head">
                    <p class="rtc-form-section__title"><span class="rtc-form-section__num">1</span>Meeting details</p>
                    <p class="rtc-form-section__sub">Basic information about the meeting.</p>
                </div>
                <div class="rtc-form-grid">
                    <div class="rtc-field rtc-field--full">
                        <label for="rtc-meeting-title">Meeting title <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-title" class="rtc-input" name="title" placeholder="e.g., 1st Quarter Management Committee Meeting" autocomplete="off" required>
                        <span class="rtc-field__hint">Use the official name of the meeting.</span>
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-type">Type of meeting <span class="rtc-required">*</span></label>
                        <select id="rtc-meeting-type" class="rtc-select" name="type" required>${typeOptions(config.meeting_types, { includePlaceholder: true })}</select>
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-date">Date of meeting <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-date" class="rtc-input" type="date" name="date" value="${escapeHtml(config.today)}" required>
                    </div>
                    <div class="rtc-field rtc-field--full">
                        <label for="rtc-meeting-purpose">Purpose of the meeting <span class="rtc-field__optional">(optional)</span></label>
                        <textarea id="rtc-meeting-purpose" class="rtc-textarea" name="purpose" rows="3" placeholder="Briefly describe what this meeting is about."></textarea>
                    </div>
                </div>
            </div>

            <div class="rtc-form-section rtc-form-step" data-rtc-step="2" hidden>
                <div class="rtc-form-section__head">
                    <p class="rtc-form-section__title"><span class="rtc-form-section__num">2</span>Schedule and venue</p>
                    <p class="rtc-form-section__sub">When and where the meeting happened (or will happen).</p>
                </div>
                <div class="rtc-form-grid">
                    <div class="rtc-field">
                        <label for="rtc-meeting-start">Start time <span class="rtc-field__optional">(optional)</span></label>
                        <input id="rtc-meeting-start" class="rtc-input" type="time" name="start">
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-end">End time <span class="rtc-field__optional">(optional)</span></label>
                        <input id="rtc-meeting-end" class="rtc-input" type="time" name="end">
                    </div>
                    <div class="rtc-field rtc-field--full">
                        <label for="rtc-meeting-venue">Venue or online meeting link <span class="rtc-field__optional">(optional)</span></label>
                        <input id="rtc-meeting-venue" class="rtc-input" name="venue" placeholder="e.g., RTC Conference Room, or paste a Zoom/Teams link">
                        <span class="rtc-field__hint">You can type a room name or paste an online meeting link.</span>
                    </div>
                </div>
            </div>

            <div class="rtc-form-section rtc-form-step" data-rtc-step="3" hidden>
                <div class="rtc-form-section__head">
                    <p class="rtc-form-section__title"><span class="rtc-form-section__num">3</span>People in charge</p>
                    <p class="rtc-form-section__sub">Who organized and led the meeting.</p>
                </div>
                <div class="rtc-form-grid">
                    <div class="rtc-field">
                        <label for="rtc-meeting-unit">Office / unit that called the meeting <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-unit" class="rtc-input" name="unit" placeholder="e.g., Regional Training Center" required>
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-chair">Presiding officer / chair <span class="rtc-field__optional">(optional)</span></label>
                        <input id="rtc-meeting-chair" class="rtc-input" name="chair" placeholder="Name of the person who led the meeting">
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-secretariat">Secretariat / minutes taker <span class="rtc-field__optional">(optional)</span></label>
                        <input id="rtc-meeting-secretariat" class="rtc-input" name="secretariat" placeholder="Name of the person who wrote the minutes">
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-attendees">Number of attendees <span class="rtc-field__optional">(optional)</span></label>
                        <input id="rtc-meeting-attendees" class="rtc-input" name="attendees" type="number" min="0" inputmode="numeric" value="0" placeholder="0">
                    </div>
                </div>
            </div>

            <div class="rtc-form-section rtc-form-step" data-rtc-step="4" hidden>
                <div class="rtc-form-section__head">
                    <p class="rtc-form-section__title"><span class="rtc-form-section__num">4</span>Minutes</p>
                    <p class="rtc-form-section__sub">Add the approved minutes link when it is available.</p>
                </div>
                <div class="rtc-form-grid">
                    <div class="rtc-field rtc-field--full">
                        <label for="rtc-meeting-minutes">Minutes link (Google Sheets / SharePoint) <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-minutes" class="rtc-input" name="minutes" type="url" inputmode="url" placeholder="https://docs.google.com/spreadsheets/..." required>
                        <span class="rtc-field__hint">Paste the Google Sheet or SharePoint link to the minutes. This is needed before saving the meeting record.</span>
                    </div>
                </div>
                <p class="rtc-form-note"><i class="fas fa-circle-check" aria-hidden="true"></i><span>When you save, this meeting will be marked <strong>For Approval</strong>. An administrator will review it before it becomes <strong>Approved</strong>.</span></p>
            </div>

            <div class="rtc-form-actions rtc-form-actions--stepper">
                <button type="button" class="rtc-btn" data-rtc-action="modal-close">Cancel</button>
                <div class="rtc-form-actions__nav">
                    <button type="button" class="rtc-btn" data-rtc-action="form-prev" hidden><i class="fas fa-arrow-left" aria-hidden="true"></i>Back</button>
                    <button type="button" class="rtc-btn rtc-btn--primary" data-rtc-action="form-next">Next <i class="fas fa-arrow-right" aria-hidden="true"></i></button>
                    <button type="submit" class="rtc-btn rtc-btn--primary" data-rtc-form-submit hidden><i class="fas fa-floppy-disk" aria-hidden="true"></i>Save meeting record</button>
                </div>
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
        ? `<button type="button" class="rtc-link rtc-link--button" data-rtc-action="open-minutes" data-url="${escapeHtml(meeting.minutes)}">Open approved minutes <i class="fas fa-arrow-up-right-from-square" aria-hidden="true"></i></button>`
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
