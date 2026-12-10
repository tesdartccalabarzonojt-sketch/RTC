const TRAVEL_RANGE = 10;

/**
 * Moves decorative background layers in response to pointer movement. Each
 * layer supplies its own factor, so adding layers needs no code changes.
 */
export class Parallax {
    #layers;
    #range;
    #document;
    #window;

    constructor({ layers = [], range = TRAVEL_RANGE, documentRef = document, windowRef = window }) {
        this.#layers = layers.filter(({ element }) => element);
        this.#range = range;
        this.#document = documentRef;
        this.#window = windowRef;
    }

    start() {
        if (this.#layers.length === 0) {
            return;
        }

        this.#document.addEventListener('mousemove', this.#handleMouseMove);
    }

    #handleMouseMove = (event) => {
        const x = (event.clientX / this.#window.innerWidth - 0.5) * this.#range;
        const y = (event.clientY / this.#window.innerHeight - 0.5) * this.#range;

        this.#layers.forEach(({ element, factor }) => {
            element.style.transform = `translate(${x * factor}px, ${y * factor}px)`;
        });
    };
}
