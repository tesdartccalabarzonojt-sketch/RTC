/**
 * Connects "See details" buttons to an injected access dialog. Triggers carry
 * their own title and message in data attributes, so new datasets need no
 * JavaScript changes (Open/Closed Principle).
 */
export class DatasetTriggers {
    #triggers;
    #dialog;

    constructor({ triggers, dialog }) {
        this.#triggers = triggers;
        this.#dialog = dialog;
    }

    start() {
        this.#triggers.forEach((trigger) => {
            trigger.addEventListener('click', () => this.#open(trigger));
        });
    }

    #open(trigger) {
        this.#dialog.open({
            title: trigger.dataset.datasetTitle,
            message: trigger.dataset.datasetMessage,
            trigger,
        });
    }
}
