import { select, selectAll } from '../../core/dom.js';
import { BokehField } from '../../effects/BokehField.js';
import { LogoAnimation } from '../../effects/LogoAnimation.js';
import { Parallax } from '../../effects/Parallax.js';
import { NotificationView } from '../../ui/NotificationView.js';
import { AccountMenu } from '../../ui/AccountMenu.js';
import { TransitionOverlay } from '../../ui/TransitionOverlay.js';
import { StartupActions } from './StartupActions.js';

/**
 * Composition root for the startup page.
 */
export function createStartup({ root = document, container = document.body } = {}) {
    const notification = new NotificationView({ container, duration: 3200 });
    const overlay = new TransitionOverlay({
        element: select('[data-transition-overlay]', root),
        duration: 1600,
    });

    const actions = new StartupActions({
        buttons: selectAll('.action-btn', root),
        overlay,
        notifier: notification,
    });

    return {
        start() {
            new BokehField({ container: select('[data-bokeh]', root) }).start();
            actions.start();
            new AccountMenu({ menu: select('[data-account-menu]', root) }).start();

            new LogoAnimation({
                logo: select('.brand-logo', root),
                spinMs: 1400,
                idleAnimation: 'none',
            }).start();

            new Parallax({
                range: 14,
                layers: [{ element: select('.backdrop-grid', root), factor: 1.2 }],
            }).start();

            console.log('TESDA RTC Calabarzon Startup Page loaded successfully.');
            return this;
        },
    };
}
