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

    const date = new Date(`${value}T00:00:00`);
    if (Number.isNaN(date.getTime())) {
        return escapeHtml(value);
    }

    return date.toLocaleDateString('en-PH', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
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
