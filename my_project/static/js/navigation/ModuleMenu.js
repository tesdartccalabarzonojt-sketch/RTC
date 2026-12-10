const PRESS_SCALE = 'scale(0.95)';
const PRESS_RELEASE_MS = 150;
const NAVIGATION_DELAY_MS = 240;

/**
 * Owns dashboard tile activation: press feedback and opening a module.
 * Collaborators are injected, so the menu does not depend on concrete
 * ripple/notification implementations (Dependency Inversion Principle).
 * Tiles without a route stay as placeholders and only announce themselves.
 */
export class ModuleMenu {
    #items;
    #ripple;
    #notifier;
    #navigate;

    constructor({
        items,
        ripple,
        notifier,
        navigate = (url) => window.location.assign(url),
    }) {
        this.#items = items;
        this.#ripple = ripple;
        this.#notifier = notifier;
        this.#navigate = navigate;
    }

    start() {
        this.#items.forEach((item) => {
            item.addEventListener('click', (event) => this.#handleClick(event, item));
            item.addEventListener('mouseleave', () => {
                item.style.background = '';
            });
        });
    }

    open(item) {
        const moduleName = item.dataset.module ?? 'unknown';
        const href = item.getAttribute('href');
        const isPlaceholder = !href || href === '#';

        console.log(`Navigating to: ${moduleName}`);

        item.style.transform = PRESS_SCALE;
        window.setTimeout(() => {
            item.style.transform = '';
        }, PRESS_RELEASE_MS);

        this.#notifier.show({
            icon: isPlaceholder ? 'fa-circle-info' : 'fa-arrow-right',
            segments: [
                { text: 'Opening ' },
                { text: moduleName.toUpperCase(), strong: true },
                { text: isPlaceholder ? ' module...' : '...' },
            ],
        });

        if (!isPlaceholder) {
            window.setTimeout(() => this.#navigate(href), NAVIGATION_DELAY_MS);
        }
    }

    #handleClick(event, item) {
        const href = item.getAttribute('href');
        const isPlaceholder = !href || href === '#';
        const opensInNewTab = event.metaKey || event.ctrlKey || event.shiftKey || event.altKey;

        if (!isPlaceholder && opensInNewTab) {
            return;
        }

        event.preventDefault();
        this.#ripple.play(event, item);
        this.open(item);
    }
}
