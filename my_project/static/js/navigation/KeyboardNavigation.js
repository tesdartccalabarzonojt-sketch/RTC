const HIGHLIGHT_BACKGROUND = 'rgba(65, 105, 225, 0.16)';

/**
 * Arrow-key navigation for a list of focusable items. Activation is delegated
 * through the onActivate callback, so this class has no knowledge of menus or
 * modules (Single Responsibility / Dependency Inversion).
 */
export class KeyboardNavigation {
    #items;
    #onActivate;
    #document;
    #currentIndex = -1;

    constructor({ items, onActivate, documentRef = document }) {
        this.#items = items;
        this.#onActivate = onActivate;
        this.#document = documentRef;
    }

    start() {
        this.#document.addEventListener('keydown', this.#handleKeydown);
    }

    #handleKeydown = (event) => {
        if (this.#items.length === 0) {
            return;
        }

        switch (event.key) {
            case 'ArrowDown':
            case 'ArrowRight':
                event.preventDefault();
                this.#move(1);
                break;
            case 'ArrowUp':
            case 'ArrowLeft':
                event.preventDefault();
                this.#move(-1);
                break;
            case 'Enter':
                if (this.#currentIndex >= 0) {
                    this.#onActivate(this.#items[this.#currentIndex]);
                }
                break;
            case 'Escape':
                this.#clear();
                break;
            default:
                break;
        }
    };

    #move(step) {
        this.#currentIndex = (this.#currentIndex + step + this.#items.length) % this.#items.length;

        this.#clearHighlights();
        const item = this.#items[this.#currentIndex];
        item.focus();
        item.style.background = HIGHLIGHT_BACKGROUND;
    }

    #clearHighlights() {
        this.#items.forEach((item) => {
            item.style.background = '';
        });
    }

    #clear() {
        this.#clearHighlights();
        this.#currentIndex = -1;
    }
}
