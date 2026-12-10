import { createComplianceAudit } from './app.js';

function bootstrap() {
    createComplianceAudit().start();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bootstrap, { once: true });
} else {
    bootstrap();
}
