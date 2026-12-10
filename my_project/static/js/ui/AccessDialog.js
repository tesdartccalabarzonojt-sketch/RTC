/**
 * Presents restricted-dataset explanations in the native dialog element.
 * Content and focus restoration live here so triggers only describe what to
 * show (Single Responsibility).
 */
export class AccessDialog {
    #dialog;
    #title;
    #message;
    #lastTrigger = null;

    constructor({ dialog, title, message }) {
        this.#dialog = dialog;
        this.#title = title;
        this.#message = message;
    }

    start() {
        if (!this.#dialog) {
            return;
        }

        this.#dialog.querySelectorAll('[data-dialog-close]').forEach((button) => {
            button.addEventListener('click', () => this.close());
        });

        this.#dialog.addEventListener('click', (event) => {
            if (event.target === this.#dialog) {
                this.close();
            }
        });

        this.#dialog.addEventListener('close', () => {
            this.#lastTrigger?.focus();
            this.#lastTrigger = null;
        });
    }

    open({ title = 'Access restricted', message = '', trigger = null } = {}) {
        if (!this.#dialog) {
            return;
        }

        this.#lastTrigger = trigger;

        if (this.#title) {
            this.#title.textContent = title;
        }
        if (this.#message) {
            this.#message.textContent = message;
        }

        if (typeof this.#dialog.showModal === 'function') {
            this.#dialog.showModal();
            return;
        }

        this.#dialog.setAttribute('open', '');
    }

    close() {
        if (!this.#dialog?.open) {
            return;
        }

        if (typeof this.#dialog.close === 'function') {
            this.#dialog.close();
            return;
        }

        this.#dialog.removeAttribute('open');
    }
}
