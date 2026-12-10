/**
 * Startup action buttons (START / LEARN MORE): shows the transition overlay,
 * then either navigates to the button's `data-target` or reports completion
 * through the injected notifier. Button-specific behavior comes from the
 * markup, so new actions need no code changes here.
 */
export class StartupActions {
    #buttons;
    #overlay;
    #notifier;

    constructor({ buttons, overlay, notifier }) {
        this.#buttons = buttons;
        this.#overlay = overlay;
        this.#notifier = notifier;
    }

    start() {
        this.#buttons.forEach((button) => {
            button.addEventListener('click', () => this.#activate(button));
        });
    }

    #activate(button) {
        const label = button.dataset.label ?? button.dataset.action ?? 'Action';
        const target = button.dataset.target;

        this.#overlay.show(`Loading ${label}...`, () => {
            if (target) {
                window.location.assign(target);
                return;
            }

            this.#notifier.show({
                icon: 'fa-circle-check',
                segments: [
                    { text: label, strong: true },
                    { text: ' is coming soon.' },
                ],
            });
        });
    }
}
