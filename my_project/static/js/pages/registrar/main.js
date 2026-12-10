import { createRegistrar } from './app.js';

function bootstrap() {
    createRegistrar().start();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap, { once: true });
} else {
    bootstrap();
}
