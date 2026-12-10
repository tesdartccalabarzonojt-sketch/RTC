/**
 * Bottom dock behaviour shared by the Programs and Special Clients pages.
 * Real links navigate natively; placeholder destinations are announced with a
 * toast. The label is read from the markup, so new destinations need no
 * JavaScript changes (Open/Closed Principle).
 */
export class DockActions {
    #items;
    #notifier;

    constructor({ items, notifier }) {
        this.#items = items;
        this.#notifier = notifier;
    }

    start() {
        this.#items.forEach((item) => {
            item.addEventListener('click', () => this.#announce(item));
        });
    }

    #announce(item) {
        const label = item.querySelector('.dock-label')?.textContent?.trim() || 'This section';

        this.#notifier.show({
            icon: 'fa-compass',
            segments: [
                { text: label, strong: true },
                { text: ' is coming soon.' },
            ],
        });
    }
}
