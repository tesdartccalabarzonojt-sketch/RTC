const PULSE_SCALE = 'scale(1.2)';
const PULSE_MS = 200;

/**
 * Handles header icon buttons. The click feedback lives here; individual
 * button behaviour can be attached later without changing this class.
 */
export class HeaderActions {
    #buttons;

    constructor({ buttons }) {
        this.#buttons = buttons;
    }

    start() {
        this.#buttons.forEach((button) => {
            button.addEventListener('click', () => this.#handleClick(button));
        });
    }

    #handleClick(button) {
        const action = button.title || button.dataset.action || 'action';

        console.log(`Clicked: ${action}`);

        button.style.transform = PULSE_SCALE;
        window.setTimeout(() => {
            button.style.transform = '';
        }, PULSE_MS);
    }
}
