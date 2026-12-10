/**
 * Opens the full dataset records in a native dialog from a compact preview.
 * Triggers name their dialog through data-monitor-open, so adding another
 * previewed dataset needs no JavaScript changes (Open/Closed Principle).
 */
export class MonitorDialog {
    #triggers;
    #root;
    #lastTrigger = null;

    constructor({ triggers, root = document }) {
        this.#triggers = triggers;
        this.#root = root;
    }

    start() {
        if (!this.#triggers.length) {
            return;
        }

        this.#triggers.forEach((trigger) => {
            trigger.addEventListener('click', () => this.#open(trigger));
        });

        this.#root.querySelectorAll('[data-monitor-dialog]').forEach((dialog) => {
            dialog.querySelectorAll('[data-monitor-close]').forEach((button) => {
                button.addEventListener('click', () => this.#close(dialog));
            });

            dialog.addEventListener('click', (event) => {
                if (event.target === dialog) {
                    this.#close(dialog);
                }
            });

            dialog.addEventListener('close', () => {
                this.#lastTrigger?.focus();
                this.#lastTrigger = null;
            });
        });
    }

    #open(trigger) {
        const dialog = this.#root.querySelector(
            `[data-monitor-dialog="${trigger.dataset.monitorOpen}"]`,
        );
        if (!dialog) {
            return;
        }

        this.#lastTrigger = trigger;

        if (typeof dialog.showModal === 'function') {
            dialog.showModal();
            return;
        }

        dialog.setAttribute('open', '');
    }

    #close(dialog) {
        if (!dialog?.open) {
            return;
        }

        if (typeof dialog.close === 'function') {
            dialog.close();
            return;
        }

        dialog.removeAttribute('open');
    }
}
