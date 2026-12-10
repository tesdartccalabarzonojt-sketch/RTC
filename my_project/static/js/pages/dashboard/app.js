import { select, selectAll } from '../../core/dom.js';
import { BokehField } from '../../effects/BokehField.js';
import { LogoAnimation } from '../../effects/LogoAnimation.js';
import { Parallax } from '../../effects/Parallax.js';
import { RippleEffect } from '../../effects/RippleEffect.js';
import { KeyboardNavigation } from '../../navigation/KeyboardNavigation.js';
import { ModuleMenu } from '../../navigation/ModuleMenu.js';
import { HeaderActions } from '../../ui/HeaderActions.js';
import { AccountMenu } from '../../ui/AccountMenu.js';
import { NotificationView } from '../../ui/NotificationView.js';

/**
 * Composition root for the dashboard page. Concrete components are created
 * here and injected into collaborators (Dependency Inversion Principle).
 */
export function createDashboard({ root = document, container = document.body } = {}) {
    const menuItems = selectAll('.menu-item', root);
    const notification = new NotificationView({ container, duration: 2800 });

    const menu = new ModuleMenu({
        items: menuItems,
        ripple: new RippleEffect(),
        notifier: notification,
    });

    return {
        start() {
            new BokehField({
                container: select('[data-bokeh]', root),
                initialCount: 16,
                spawnInterval: 3000,
            }).start();

            menu.start();

            new KeyboardNavigation({
                items: menuItems,
                onActivate: (item) => menu.open(item),
                documentRef: root,
            }).start();

            new HeaderActions({ buttons: selectAll('.icon-btn', root) }).start();

            new AccountMenu({ menu: select('[data-account-menu]', root) }).start();

            new Parallax({
                range: 14,
                layers: [{ element: select('.backdrop-grid', root), factor: 1.2 }],
            }).start();

            new LogoAnimation({
                logo: select('.brand-logo', root),
                spinMs: 1400,
                idleAnimation: 'none',
            }).start();

            console.log('TESDA RTC Calabarzon Interface loaded successfully.');
            return this;
        },
    };
}
