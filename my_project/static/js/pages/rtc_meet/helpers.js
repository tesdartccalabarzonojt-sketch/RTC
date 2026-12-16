export function escapeHtml(value = '') {
    return String(value).replace(
        /[&<>"']/g,
        (character) =>
            ({
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                '"': '&quot;',
                "'": '&#39;',
            })[character],
    );
}

export function formatDate(value) {
    if (!value) {
        return '—';
    }

    const raw = String(value);
    const date = raw.includes('T') ? new Date(raw) : new Date(`${raw}T00:00:00`);
    if (Number.isNaN(date.getTime())) {
        return escapeHtml(raw);
    }

    return date.toLocaleDateString('en-PH', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
    });
}

export function formatDateTime(value) {
    if (!value) {
        return '—';
    }

    const date = new Date(String(value));
    if (Number.isNaN(date.getTime())) {
        return formatDate(value);
    }

    return date.toLocaleString('en-PH', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
    });
}

export function formatTime(value) {
    if (!value) {
        return '';
    }

    const raw = String(value).trim();
    const match = raw.match(/^(\d{1,2}):(\d{2})/);
    if (!match) {
        return raw;
    }

    const date = new Date();
    date.setHours(Number(match[1]), Number(match[2]), 0, 0);
    if (Number.isNaN(date.getTime())) {
        return raw;
    }

    return date.toLocaleTimeString('en-PH', {
        hour: 'numeric',
        minute: '2-digit',
    });
}

export function todayISO() {
    return new Date().toISOString().slice(0, 10);
}

export function statusTone(status) {
    if (['Completed', 'Approved', 'Conducted'].includes(status)) {
        return 'green';
    }
    if (['Delayed', 'Overdue', 'Rejected'].includes(status)) {
        return 'red';
    }
    if (['Ongoing', 'For Approval', 'Pending'].includes(status)) {
        return 'amber';
    }
    return '';
}

export function statusPill(status) {
    const tone = statusTone(status);
    const modifier = tone ? ` rtc-pill--${tone}` : '';
    return `<span class="rtc-pill${modifier}">${escapeHtml(status)}</span>`;
}

export function isOverdue(action, today = todayISO()) {
    if (!action.due || action.status === 'Completed') {
        return false;
    }
    return action.due < today;
}

export function downloadFile(data, name, type) {
    const anchor = document.createElement('a');
    const url = URL.createObjectURL(new Blob([data], { type }));
    anchor.href = url;
    anchor.download = name;
    anchor.click();
    URL.revokeObjectURL(url);
}
