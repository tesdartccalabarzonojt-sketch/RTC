import { escapeHtml, formatDate, formatDateTime, formatTime, statusPill } from './helpers.js';

function typeOptions(types, { includePlaceholder = false, selected = '' } = {}) {
    const placeholder = includePlaceholder
        ? `<option value="" disabled ${selected ? '' : 'selected'}>Select a meeting type</option>`
        : '';
    const options = types
        .map((type) => `<option value="${escapeHtml(type)}"${type === selected ? ' selected' : ''}>${escapeHtml(type)}</option>`)
        .join('');

    return `${placeholder}${options}`;
}

function escAttr(value) {
    return escapeHtml(value ?? '');
}

export function meetingFormMarkup(config, meeting = null) {
    const isEdit = Boolean(meeting);
    const m = meeting || {};
    return `
        <form class="rtc-form" data-rtc-form="${isEdit ? 'meeting-edit' : 'meeting'}" data-rtc-meeting-id="${escAttr(m.id || '')}" data-rtc-stepper>
            <div class="rtc-form-intro">
                <p class="rtc-form-intro__title"><i class="fas ${isEdit ? 'fa-pen' : 'fa-pen-to-square'}" aria-hidden="true"></i>${isEdit ? 'Edit meeting' : 'Register a meeting'}</p>
                <p class="rtc-form-intro__text">${isEdit ? `Update the details for <strong>${escAttr(m.id || '')}</strong>. All fields are required.` : 'Fill this out one step at a time. All fields are required.'}</p>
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
                        <input id="rtc-meeting-title" class="rtc-input" name="title" value="${escAttr(m.title || '')}" placeholder="e.g., 1st Quarter Management Committee Meeting" autocomplete="off" required>
                        <span class="rtc-field__hint">Use the official name of the meeting.</span>
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-type">Type of meeting <span class="rtc-required">*</span></label>
                        <select id="rtc-meeting-type" class="rtc-select" name="type" required>${typeOptions(config.meeting_types, { includePlaceholder: true, selected: m.type || '' })}</select>
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-date">Date of meeting <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-date" class="rtc-input" type="date" name="date" value="${escAttr(m.date || config.today)}" required>
                    </div>
                    <div class="rtc-field rtc-field--full">
                        <label for="rtc-meeting-purpose">Purpose of the meeting <span class="rtc-field__optional">(optional)</span></label>
                        <textarea id="rtc-meeting-purpose" class="rtc-textarea" name="purpose" rows="3" placeholder="Briefly describe what this meeting is about." required>${escAttr(m.purpose || '')}</textarea>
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
                        <label for="rtc-meeting-start">Start time <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-start" class="rtc-input" type="time" name="start" value="${escAttr(m.start || '')}" required>
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-end">End time <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-end" class="rtc-input" type="time" name="end" value="${escAttr(m.end || '')}" required>
                    </div>
                    <div class="rtc-field rtc-field--full">
                        <label for="rtc-meeting-venue">Venue or online meeting link <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-venue" class="rtc-input" name="venue" value="${escAttr(m.venue || '')}" placeholder="e.g., RTC Conference Room, or paste a Zoom/Teams link" required>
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
                        <input id="rtc-meeting-unit" class="rtc-input" name="unit" value="${escAttr(m.unit || '')}" placeholder="e.g., Regional Training Center" required>
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-chair">Presiding officer / chair <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-chair" class="rtc-input" name="chair" value="${escAttr(m.chair || '')}" placeholder="Name of the person who led the meeting" required>
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-secretariat">Secretariat / minutes taker <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-secretariat" class="rtc-input" name="secretariat" value="${escAttr(m.secretariat || '')}" placeholder="Name of the person who wrote the minutes" required>
                    </div>
                    <div class="rtc-field">
                        <label for="rtc-meeting-attendees">Number of attendees <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-attendees" class="rtc-input" name="attendees" type="number" min="0" inputmode="numeric" value="${escAttr(m.attendees ?? 0)}" placeholder="0" required>
                    </div>
                </div>
            </div>

            <div class="rtc-form-section rtc-form-step" data-rtc-step="4" hidden>
                <div class="rtc-form-section__head">
                    <p class="rtc-form-section__title"><span class="rtc-form-section__num">4</span>Agenda, agreements, and minutes</p>
                    <p class="rtc-form-section__sub">Record what was discussed, what was agreed, and link the minutes.</p>
                </div>
                <div class="rtc-form-grid">
                    <div class="rtc-field rtc-field--full">
                        <label for="rtc-meeting-agenda">Agenda / discussion items <span class="rtc-required">*</span></label>
                        <textarea id="rtc-meeting-agenda" class="rtc-textarea" name="agenda" rows="4" placeholder="One item per line&#10;e.g., Review Q1 targets&#10;Discuss facility concerns" required>${escAttr((m.agenda || []).map((a) => a && (a.title || a.text || '')).filter(Boolean).join('\n'))}</textarea>
                        <span class="rtc-field__hint">Enter one agenda/discussion item per line.</span>
                    </div>
                    <div class="rtc-field rtc-field--full">
                        <label for="rtc-meeting-agreements">Agreements / decisions <span class="rtc-required">*</span></label>
                        <textarea id="rtc-meeting-agreements" class="rtc-textarea" name="agreements" rows="4" placeholder="One item per line&#10;e.g., Approve procurement request&#10;Submit report by Friday" required>${escAttr((m.agreements || []).map((a) => a && (a.title || a.decision || a.text || '')).filter(Boolean).join('\n'))}</textarea>
                        <span class="rtc-field__hint">Enter one agreement/decision per line. Add follow-up work as Action items.</span>
                    </div>
                    <div class="rtc-field rtc-field--full">
                        <label for="rtc-meeting-minutes">Minutes link (Google Sheets / SharePoint) <span class="rtc-required">*</span></label>
                        <input id="rtc-meeting-minutes" class="rtc-input" name="minutes" type="url" inputmode="url" value="${escAttr(m.minutes || '')}" placeholder="https://docs.google.com/spreadsheets/..." required>
                        <span class="rtc-field__hint">Paste the Google Sheet or SharePoint link to the minutes. This is needed before saving the meeting record.</span>
                    </div>
                </div>
                <p class="rtc-form-note"><i class="fas fa-circle-check" aria-hidden="true"></i><span>${isEdit ? 'Saving will update this meeting record, including agenda and agreements. Approval status stays the same unless an administrator changes it.' : 'When you save, this meeting will be marked <strong>For Approval</strong>. An administrator will review it before it becomes <strong>Approved</strong>.'}</span></p>
            </div>

            <div class="rtc-form-actions rtc-form-actions--stepper">
                <button type="button" class="rtc-btn" data-rtc-action="modal-close">Cancel</button>
                <div class="rtc-form-actions__nav">
                    <button type="button" class="rtc-btn" data-rtc-action="form-prev" hidden><i class="fas fa-arrow-left" aria-hidden="true"></i>Back</button>
                    <button type="button" class="rtc-btn rtc-btn--primary" data-rtc-action="form-next">Next <i class="fas fa-arrow-right" aria-hidden="true"></i></button>
                    <button type="submit" class="rtc-btn rtc-btn--primary" data-rtc-form-submit hidden><i class="fas fa-floppy-disk" aria-hidden="true"></i>${isEdit ? 'Save changes' : 'Save meeting record'}</button>
                </div>
            </div>
        </form>`;
}

export function actionFormMarkup(store, { meetingId = '' } = {}) {
    const meetingOptions = store.meetings.length
        ? store.meetings
              .map((meeting) => {
                  const selected = meeting.id === meetingId ? ' selected' : '';
                  return `<option value="${escapeHtml(meeting.id)}"${selected}>${escapeHtml(meeting.id)} — ${escapeHtml(meeting.title)}</option>`;
              })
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
                        <span class="rtc-notice__title">${index + 1}. ${escapeHtml(item.title || 'Agenda item')}</span>
                        <span class="rtc-notice__meta">${escapeHtml(item.discussion || 'No discussion notes recorded.')}</span>
                    </div>
                </div>`,
              )
              .join('')
        : '<p class="rtc-panel__note">No agenda or discussion notes recorded for this meeting. Add them when encoding the approved minutes.</p>';

    const agreements = (meeting.agreements || []).length
        ? meeting.agreements
              .map(
                  (agreement) => {
                      const meta = [
                          agreement.owner ? `Responsible: ${escapeHtml(agreement.owner)}` : '',
                          agreement.due ? `Due: ${formatDate(agreement.due)}` : '',
                          agreement.status ? escapeHtml(agreement.status) : '',
                      ].filter(Boolean).join(' · ');
                      return `
                <div class="rtc-notice">
                    <span class="rtc-notice__dot" style="background: var(--royal-500);" aria-hidden="true"></span>
                    <div class="rtc-notice__body">
                        <span class="rtc-notice__title">${escapeHtml(agreement.title || agreement.decision || 'Agreement')}</span>
                        ${meta ? `<span class="rtc-notice__meta">${meta}</span>` : ''}
                    </div>
                </div>`;
                  },
              )
              .join('')
        : '<p class="rtc-panel__note">No agreements or decisions recorded for this meeting. Use this for decisions made; track follow-up work in Action items.</p>';

    const actionButton = config.can_register
        ? `<button type="button" class="rtc-btn rtc-btn--small" data-rtc-action="action-new" data-meeting="${escapeHtml(meeting.id)}"><i class="fas fa-plus" aria-hidden="true"></i>Add action item</button>`
        : '';

    const editButton = config.can_register
        ? `<button type="button" class="rtc-btn" data-rtc-action="meeting-edit" data-id="${escapeHtml(meeting.id)}"><i class="fas fa-pen" aria-hidden="true"></i>Edit meeting</button>`
        : '';

    const deleteButton = config.can_delete
        ? `<button type="button" class="rtc-btn rtc-btn--danger" data-rtc-action="meeting-delete" data-id="${escapeHtml(meeting.id)}"><i class="fas fa-trash" aria-hidden="true"></i>Remove meeting</button>`
        : '';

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
        : `<p class="rtc-panel__note">No action items linked to this meeting yet.${config.can_register ? ' Add one to track follow-up work.' : ''}</p>`;

    const minutes = meeting.minutes
        ? `<button type="button" class="rtc-link rtc-link--button" data-rtc-action="open-minutes" data-url="${escapeHtml(meeting.minutes)}"><i class="fas fa-file-lines" aria-hidden="true"></i>Open approved minutes <i class="fas fa-arrow-up-right-from-square" aria-hidden="true"></i></button>`
        : '<span class="rtc-muted">No approved minutes link recorded.</span>';

    const schedule = [formatTime(meeting.start), formatTime(meeting.end)].filter(Boolean).join(' – ');
    const approvalLabel = meeting.approval || 'Draft';
    const approvalMeta = meeting.approved_by
        ? `${escapeHtml(meeting.approved_by)}${meeting.approved_at ? ` · ${escapeHtml(formatDateTime(meeting.approved_at))}` : ''}`
        : 'Awaiting administrator review.';

    const approveButton = !config.can_approve
        ? ''
        : meeting.approval === 'Approved'
          ? `<button type="button" class="rtc-btn" data-rtc-action="meeting-unapprove" data-id="${escapeHtml(meeting.id)}"><i class="fas fa-rotate-left" aria-hidden="true"></i>Undo approval</button>`
          : `<button type="button" class="rtc-btn rtc-btn--primary" data-rtc-action="meeting-approve" data-id="${escapeHtml(meeting.id)}"><i class="fas fa-circle-check" aria-hidden="true"></i>Approve meeting</button>`;

    return `
        <div class="rtc-detail">
            <div class="rtc-detail__head">
                <div class="rtc-detail__heading">
                    <span class="rtc-table__primary">${escapeHtml(meeting.id)}</span>
                    <span class="rtc-detail__meta">${formatDate(meeting.date)}${schedule ? ` · ${escapeHtml(schedule)}` : ''}</span>
                </div>
                <div class="rtc-detail__badges">
                    <span class="rtc-pill">${escapeHtml(meeting.type || 'Meeting')}</span>
                    ${statusPill(approvalLabel)}
                </div>
            </div>

            <div class="rtc-detail__summary">
                <p class="rtc-detail__eyebrow">Meeting purpose</p>
                <p class="rtc-detail__purpose">${escapeHtml(meeting.purpose || 'No purpose recorded for this meeting.')}</p>
            </div>

            <div class="rtc-kv-grid">
                <div class="rtc-kv">
                    <small>Convening unit</small>
                    <b>${escapeHtml(meeting.unit || '—')}</b>
                </div>
                <div class="rtc-kv">
                    <small>Presiding officer</small>
                    <b>${escapeHtml(meeting.chair || '—')}</b>
                </div>
                <div class="rtc-kv">
                    <small>Secretariat</small>
                    <b>${escapeHtml(meeting.secretariat || '—')}</b>
                </div>
                <div class="rtc-kv">
                    <small>Venue / link</small>
                    <b>${escapeHtml(meeting.venue || '—')}</b>
                </div>
                <div class="rtc-kv">
                    <small>Schedule</small>
                    <b>${schedule ? escapeHtml(schedule) : '—'}</b>
                </div>
                <div class="rtc-kv">
                    <small>Attendees</small>
                    <b>${Number(meeting.attendees) || 0}</b>
                </div>
            </div>

            <div class="rtc-detail__status-grid">
                <div class="rtc-kv">
                    <small>Approval</small>
                    <b>${escapeHtml(approvalLabel)}</b>
                    <span class="rtc-kv__meta">${approvalMeta}</span>
                </div>
                <div class="rtc-kv">
                    <small>Approved minutes</small>
                    <b>${minutes}</b>
                </div>
            </div>

            <div class="rtc-detail-tabs" role="tablist" aria-label="Meeting details">
                <button type="button" class="rtc-detail-tab is-active" role="tab" aria-selected="true" data-rtc-detail-tab="agenda">Agenda &amp; discussion</button>
                <button type="button" class="rtc-detail-tab" role="tab" aria-selected="false" data-rtc-detail-tab="agreements">Agreements</button>
                <button type="button" class="rtc-detail-tab" role="tab" aria-selected="false" data-rtc-detail-tab="actions">Action items</button>
            </div>
            <div class="rtc-notice-list rtc-detail-pane" data-rtc-pane="agenda" role="tabpanel">${agenda}</div>
            <div class="rtc-notice-list rtc-detail-pane" data-rtc-pane="agreements" role="tabpanel" hidden>${agreements}</div>
            <div class="rtc-detail-pane" data-rtc-pane="actions" role="tabpanel" hidden>
                ${actionButton ? `<div class="rtc-inline-actions rtc-inline-actions--detail">${actionButton}</div>` : ''}
                <div class="rtc-notice-list">${linkedActions}</div>
            </div>
            <div class="rtc-form-actions">
                ${editButton}
                ${approveButton}
                ${deleteButton}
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
                ${config.can_delete ? `<button type="button" class="rtc-btn rtc-btn--danger" data-rtc-action="action-delete" data-id="${escapeHtml(action.id)}">Remove action item</button>` : ''}
                <button type="button" class="rtc-btn" data-rtc-action="modal-close">Cancel</button>
                <button type="submit" class="rtc-btn rtc-btn--primary">Submit update</button>
            </div>
        </form>`;
}
