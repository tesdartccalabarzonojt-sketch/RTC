import { createDashboard } from './app.js';

function bootstrap() {
    createDashboard().start();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap, { once: true });
} else {
    bootstrap();
}
