/**
 * Keeps a read-only workspace in step with its Google Sheet sources.
 *
 * The page embeds the dataset fingerprint it was rendered from. Every poll
 * asks the server for the current fingerprint (which also re-imports a stale
 * Google Sheet) and reloads the page when a dataset changed, so new
 * spreadsheet rows appear without pressing "Sync now" or refreshing the
 * browser. The scroll position is carried across the reload, and the poll
 * pauses while the tab is hidden or a dialog is open.
 */
export class SheetAutoRefresh {
    #url;
    #version;
    #interval;
    #isBusy;
    #document;
    #window;
    #timer;
    #running = false;
    #onVisibility;

    constructor({
        url,
        version,
        interval = 10000,
        isBusy = () => false,
        documentRef = document,
        windowRef = window,
    } = {}) {
        this.#url = url;
        this.#version = version;
        this.#interval = Number(interval) || 10000;
        this.#isBusy = isBusy;
        this.#document = documentRef;
        this.#window = windowRef;
    }

    start() {
        if (!this.#url) {
            return;
        }

        this.#running = true;
        this.#restoreScroll();

        this.#onVisibility = () => {
            if (this.#document.visibilityState !== 'visible') {
                return;
            }
            this.#window.clearTimeout(this.#timer);
            this.#poll();
        };
        this.#document.addEventListener('visibilitychange', this.#onVisibility);

        this.#schedule();
    }

    stop() {
        this.#running = false;
        this.#window.clearTimeout(this.#timer);
        if (this.#onVisibility) {
            this.#document.removeEventListener(
                'visibilitychange',
                this.#onVisibility,
            );
        }
    }

    async #poll() {
        if (!this.#running) {
            return;
        }

        if (this.#document.visibilityState === 'hidden' || this.#isBusy()) {
            this.#schedule();
            return;
        }

        try {
            const response = await fetch(this.#url, {
                headers: { Accept: 'application/json' },
                cache: 'no-store',
            });
            if (response.ok) {
                const data = await response.json();
                if (data?.version && data.version !== this.#version) {
                    this.#rememberScroll();
                    this.#window.location.reload();
                    return;
                }
            }
        } catch (error) {
            // Offline or the server restarted: try again on the next poll.
        }

        this.#schedule();
    }

    #schedule() {
        if (!this.#running) {
            return;
        }
        this.#timer = this.#window.setTimeout(() => this.#poll(), this.#interval);
    }

    #rememberScroll() {
        try {
            this.#window.sessionStorage.setItem(
                'sheet-refresh-scroll',
                String(this.#window.scrollY),
            );
        } catch (error) {
            // Storage can be unavailable in private modes; a reload still works.
        }
    }

    #restoreScroll() {
        try {
            const saved = this.#window.sessionStorage.getItem(
                'sheet-refresh-scroll',
            );
            if (saved === null) {
                return;
            }
            this.#window.sessionStorage.removeItem('sheet-refresh-scroll');
            this.#window.scrollTo(0, Number(saved) || 0);
        } catch (error) {
            // Nothing to restore.
        }
    }
}
