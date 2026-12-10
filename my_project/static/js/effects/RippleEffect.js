const RIPPLE_LIFETIME_MS = 600;

/**
 * Renders the click ripple on an element. Kept independent of menu logic so
 * any clickable element can reuse it.
 */
export class RippleEffect {
    #lifetime;

    constructor({ lifetime = RIPPLE_LIFETIME_MS } = {}) {
        this.#lifetime = lifetime;
    }

    play(event, element) {
        const ripple = document.createElement('span');
        ripple.className = 'ripple';

        const rect = element.getBoundingClientRect();
        const size = Math.max(rect.width, rect.height);
        const hasPointerPosition = Number.isFinite(event.clientX) && Number.isFinite(event.clientY);
        const x = hasPointerPosition ? event.clientX - rect.left : rect.width / 2;
        const y = hasPointerPosition ? event.clientY - rect.top : rect.height / 2;

        ripple.style.width = ripple.style.height = `${size}px`;
        ripple.style.left = `${x - size / 2}px`;
        ripple.style.top = `${y - size / 2}px`;

        element.appendChild(ripple);
        window.setTimeout(() => ripple.remove(), this.#lifetime);
    }
}
