/**
 * Closes the top-bar account menu when the pointer lands outside it or the
 * user presses Escape. The menu is a native <details> element, so it still
 * opens and closes without JavaScript.
 */
export class AccountMenu {
    #menu;
    #onDocumentClick;
    #onKeydown;

    constructor({ menu }) {
        this.#menu = menu;
    }

    start() {
        if (!this.#menu) {
            return;
        }

        this.#onDocumentClick = (event) => {
            if (this.#menu.open && !this.#menu.contains(event.target)) {
                this.#menu.open = false;
            }
        };

        this.#onKeydown = (event) => {
            if (event.key !== 'Escape' || !this.#menu.open) {
                return;
            }

            this.#menu.open = false;
            const summary = this.#menu.querySelector('summary');
            if (summary) {
                summary.focus();
            }
        };

        document.addEventListener('click', this.#onDocumentClick);
        document.addEventListener('keydown', this.#onKeydown);
    }
}
