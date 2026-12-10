import { createSpecialClients } from './app.js';

function bootstrap() {
    createSpecialClients().start();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap, { once: true });
} else {
    bootstrap();
}
