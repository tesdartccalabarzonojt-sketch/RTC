const DEFAULT_DURATION_MS = 2500;
const EXIT_ANIMATION_MS = 300;

/**
 * Presents transient toast notifications. Rendering and timing live here;
 * callers only describe content as text segments.
 */
export class NotificationView {
    #container;
    #duration;
    #element = null;

    constructor({ container = document.body, duration = DEFAULT_DURATION_MS } = {}) {
        this.#container = container;
        this.#duration = duration;
    }

    show({ segments = [], icon = 'fa-info-circle', duration = this.#duration } = {}) {
        this.dismiss();

        const element = this.#build(segments, icon);
        this.#element = element;
        this.#container.appendChild(element);

        requestAnimationFrame(() => element.classList.add('show'));
        window.setTimeout(() => this.#hide(element), duration);

        return element;
    }

    dismiss() {
        if (!this.#element) {
            return;
        }

        this.#element.remove();
        this.#element = null;
    }

    #build(segments, icon) {
        const notification = document.createElement('div');
        notification.className = 'notification';

        const content = document.createElement('div');
        content.className = 'notification-content';

        const iconElement = document.createElement('i');
        iconElement.className = `fas ${icon}`;
        iconElement.setAttribute('aria-hidden', 'true');

        const message = document.createElement('span');
        segments.forEach(({ text, strong = false }) => {
            const segment = document.createElement(strong ? 'strong' : 'span');
            segment.textContent = text;
            message.appendChild(segment);
        });

        content.append(iconElement, message);
        notification.appendChild(content);

        return notification;
    }

    #hide(element) {
        element.classList.remove('show');
        window.setTimeout(() => element.remove(), EXIT_ANIMATION_MS);
    }
}
