const DEFAULT_INITIAL_COUNT = 25;
const DEFAULT_SPAWN_INTERVAL_MS = 2000;

/**
 * Renders and continuously replenishes the decorative bokeh particles.
 */
export class BokehField {
    #container;
    #document;
    #initialCount;
    #spawnInterval;
    #timer = null;

    constructor({
        container,
        initialCount = DEFAULT_INITIAL_COUNT,
        spawnInterval = DEFAULT_SPAWN_INTERVAL_MS,
        documentRef = document,
    } = {}) {
        this.#container = container;
        this.#document = documentRef;
        this.#initialCount = initialCount;
        this.#spawnInterval = spawnInterval;
    }

    start() {
        if (!this.#container) {
            return;
        }

        this.#seed();
        this.#timer = window.setInterval(() => this.#spawn(), this.#spawnInterval);
    }

    stop() {
        if (this.#timer) {
            window.clearInterval(this.#timer);
            this.#timer = null;
        }
    }

    #seed() {
        for (let index = 0; index < this.#initialCount; index += 1) {
            this.#append({
                size: Math.random() * 60 + 20,
                left: Math.random() * 100,
                bottom: `${Math.random() * 100}%`,
                duration: Math.random() * 15 + 10,
                delay: Math.random() * 10,
                opacity: Math.random() * 0.3 + 0.1,
            });
        }
    }

    #spawn() {
        const duration = Math.random() * 12 + 8;
        const particle = this.#append({
            size: Math.random() * 50 + 15,
            left: Math.random() * 100,
            bottom: '-50px',
            duration,
        });

        window.setTimeout(() => particle.remove(), duration * 1000);
    }

    #append({ size, left, bottom, duration, delay, opacity }) {
        const particle = this.#document.createElement('div');
        particle.classList.add('bokeh');

        particle.style.width = `${size}px`;
        particle.style.height = `${size}px`;
        particle.style.left = `${left}%`;
        particle.style.bottom = bottom;
        particle.style.animationDuration = `${duration}s`;

        if (delay !== undefined) {
            particle.style.animationDelay = `${delay}s`;
        }
        if (opacity !== undefined) {
            particle.style.opacity = opacity;
        }

        this.#container.appendChild(particle);
        return particle;
    }
}
