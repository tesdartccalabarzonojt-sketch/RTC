import { select, selectAll } from '../../core/dom.js';
import { AccountMenu } from '../../ui/AccountMenu.js';
import { PasswordToggle } from '../../ui/PasswordToggle.js';

/**
 * Composition root for the account pages (login, staff list/create, and
 * dataset editing). The same module is safe on pages without password fields.
 */
export function createAccount({ root = document } = {}) {
    return {
        start() {
            new AccountMenu({ menu: select('[data-account-menu]', root) }).start();
            new PasswordToggle({
                inputs: selectAll('input[type="password"]', root),
            }).start();

            return this;
        },
    };
}
