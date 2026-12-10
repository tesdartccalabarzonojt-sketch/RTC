const SPIN_MS = 2000;
const SPIN_ITERATIONS = 3;
const IDLE_SPIN_MS = 20000;

/**
 * Restarts the logo spin when the logo is clicked, then returns to the idle
 * infinite animation.
 */
export class LogoAnimation {
    #logo;
    #idleAnimation;

    constructor({
        logo,
        spinMs = SPIN_MS,
        iterations = SPIN_ITERATIONS,
        idleSpinMs = IDLE_SPIN_MS,
        idleAnimation = `logoSpin ${idleSpinMs}ms linear infinite`,
    } = {}) {
        this.#logo = logo;
        this.#idleAnimation = idleAnimation;
        this.spinMs = spinMs;
        this.iterations = iterations;
        this.idleSpinMs = idleSpinMs;
    }

    start() {
        if (!this.#logo) {
            return;
        }

        this.#logo.style.cursor = 'pointer';
        this.#logo.addEventListener('click', this.#handleClick);
    }

    #handleClick = () => {
        this.#logo.style.animation = 'none';
        void this.#logo.offsetHeight; // Force reflow so the animation restarts.
        this.#logo.style.animation = `logoSpin ${this.spinMs}ms linear ${this.iterations}`;

        window.setTimeout(() => {
            this.#logo.style.animation = this.#idleAnimation;
        }, this.spinMs * this.iterations);
    };
}
