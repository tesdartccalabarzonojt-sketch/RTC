import { createRtcMeet } from './app.js';

function bootstrap() {
    createRtcMeet().start();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap, { once: true });
} else {
    bootstrap();
}
