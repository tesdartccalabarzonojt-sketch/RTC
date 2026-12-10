import { createAccount } from './app.js';

function bootstrap() {
    createAccount().start();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap, { once: true });
} else {
    bootstrap();
}
