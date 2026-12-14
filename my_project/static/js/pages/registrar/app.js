import { readJson, select, selectAll } from '../../core/dom.js';
import { BokehField } from '../../effects/BokehField.js';
import { LogoAnimation } from '../../effects/LogoAnimation.js';
import { Parallax } from '../../effects/Parallax.js';
import { AccessDialog } from '../../ui/AccessDialog.js';
import { AccountMenu } from '../../ui/AccountMenu.js';
import { DatasetTriggers } from '../../ui/DatasetTriggers.js';
import { DockActions } from '../../ui/DockActions.js';
import { MonitorDialog } from '../../ui/MonitorDialog.js';
import { NotificationView } from '../../ui/NotificationView.js';
import { SheetAutoRefresh } from '../../ui/SheetAutoRefresh.js';

/**
 * Composition root for the Programs page. Concrete components are created
 * here and injected into collaborators (Dependency Inversion Principle).
 */
export function createRegistrar({ root = document, container = document.body } = {}) {
    const notification = new NotificationView({ container, duration: 2800 });

    const dialog = new AccessDialog({
        dialog: select('[data-access-dialog]', root),
        title: select('[data-dialog-title]', root),
        message: select('[data-dialog-message]', root),
    });

    return {
        start() {
            new BokehField({
                container: select('[data-bokeh]', root),
                initialCount: 16,
                spawnInterval: 3200,
            }).start();

            new Parallax({
                range: 14,
                layers: [{ element: select('.backdrop-grid', root), factor: 1.2 }],
            }).start();

            new LogoAnimation({
                logo: select('.brand-logo', root),
                spinMs: 1400,
                idleAnimation: 'none',
            }).start();

            dialog.start();
            new AccountMenu({ menu: select('[data-account-menu]', root) }).start();
            new DatasetTriggers({
                triggers: selectAll('[data-dataset-title]', root),
                dialog,
            }).start();

            new MonitorDialog({
                triggers: selectAll('[data-monitor-open]', root),
                root,
            }).start();

            new DockActions({
                items: selectAll('[data-dock-action]', root),
                notifier: notification,
            }).start();

            const watch = readJson('#sheet-watch', root);
            if (watch) {
                new SheetAutoRefresh({
                    url: watch.url,
                    version: watch.version,
                    interval: watch.interval,
                    isBusy: () => Boolean(select('dialog[open]', root)),
                }).start();
            }

            console.log('Programs workspace loaded successfully.');
            return this;
        },
    };
}
