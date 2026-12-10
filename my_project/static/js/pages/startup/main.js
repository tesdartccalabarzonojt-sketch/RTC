import { createStartup } from './app.js';

function bootstrap() {
    createStartup().start();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap, { once: true });
} else {
    bootstrap();
}
