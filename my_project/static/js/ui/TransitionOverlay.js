const DEFAULT_DURATION_MS = 2500;

/**
 * Full-screen loading overlay used between startup and the dashboard.
 */
export class TransitionOverlay {
    #element;
    #duration;

    constructor({ element, duration = DEFAULT_DURATION_MS }) {
        this.#element = element;
        this.#duration = duration;
    }

    show(message, onComplete) {
        if (!this.#element) {
            return;
        }

        const text = this.#element.querySelector('.loader-text');
        if (text) {
            text.textContent = message;
        }

        this.#element.classList.add('active');
        this.#element.setAttribute('aria-hidden', 'false');

        window.setTimeout(() => {
            this.#element.classList.remove('active');
            this.#element.setAttribute('aria-hidden', 'true');
            onComplete?.();
        }, this.#duration);
    }
}
