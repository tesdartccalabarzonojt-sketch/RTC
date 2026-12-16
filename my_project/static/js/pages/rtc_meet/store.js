function normalize(data) {
    return {
        meetings: Array.isArray(data?.meetings) ? data.meetings : [],
        actions: Array.isArray(data?.actions) ? data.actions : [],
    };
}

function csrfToken() {
    const match = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
    if (match) {
        return decodeURIComponent(match[1]);
    }

    const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    return input ? input.value : '';
}

/**
 * Reads the server-backed RTC-MEET registers. The page supplies the initial
 * state, and every change goes through the JSON endpoint so permissions are
 * always enforced by Django. No records are stored in the browser.
 */
export class RtcMeetStore {
    #data;
    #config;

    constructor({ data = {}, config = {} } = {}) {
        this.#data = normalize(data);
        this.#config = config;
    }

    get config() {
        return this.#config;
    }

    get meetings() {
        return this.#data.meetings;
    }

    get actions() {
        return this.#data.actions;
    }

    exportJSON() {
        return JSON.stringify(this.#data, null, 2);
    }

    findMeeting(id) {
        return this.#data.meetings.find((meeting) => meeting.id === id) || null;
    }

    findAction(id) {
        return this.#data.actions.find((action) => action.id === id) || null;
    }

    actionsForMeeting(id) {
        return this.#data.actions.filter((action) => action.meeting === id);
    }

    addMeeting(payload) {
        return this.#post('meeting-create', payload);
    }

    updateMeeting(reference, payload) {
        return this.#post('meeting-update', { reference, ...payload });
    }

    deleteMeeting(reference) {
        return this.#post('meeting-delete', { reference });
    }

    approveMeeting(reference) {
        return this.#post('meeting-approve', { reference });
    }

    unapproveMeeting(reference) {
        return this.#post('meeting-unapprove', { reference });
    }

    addAction(payload) {
        return this.#post('action-create', payload);
    }

    updateAction(reference, changes) {
        return this.#post('action-update', { reference, ...changes });
    }

    deleteAction(reference) {
        return this.#post('action-delete', { reference });
    }

    async #post(action, payload) {
        const response = await fetch(this.#config.api_url, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken(),
            },
            body: JSON.stringify({ action, ...payload }),
        });

        let data = {};
        try {
            data = await response.json();
        } catch {
            data = {};
        }

        if (!response.ok || data.ok === false) {
            throw new Error(
                data.error || 'The RTC-MEET register could not be updated.',
            );
        }

        this.#data = normalize(data);
        return data;
    }
}
