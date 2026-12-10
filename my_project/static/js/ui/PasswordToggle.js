/**
 * Adds a show/hide control to password inputs.
 *
 * The toggle is created at runtime so every password field on the account
 * pages gets the same affordance without customising each Django widget.
 */
export class PasswordToggle {
    #inputs;

    constructor({ inputs }) {
        this.#inputs = inputs;
    }

    start() {
        this.#inputs.forEach((input) => this.#enhance(input));
    }

    #enhance(input) {
        if (!input || input.dataset.passwordToggleReady) {
            return;
        }

        const wrapper = document.createElement('div');
        wrapper.className = 'password-field';
        input.parentNode.insertBefore(wrapper, input);
        wrapper.appendChild(input);

        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'password-toggle';
        button.setAttribute('aria-label', 'Show password');
        button.setAttribute('aria-pressed', 'false');
        button.innerHTML = '<i class="fas fa-eye" aria-hidden="true"></i>';
        wrapper.appendChild(button);

        input.dataset.passwordToggleReady = 'true';

        button.addEventListener('click', () => {
            const showing = input.type === 'text';

            input.type = showing ? 'password' : 'text';
            button.setAttribute('aria-pressed', String(!showing));
            button.setAttribute(
                'aria-label',
                showing ? 'Show password' : 'Hide password',
            );

            const icon = button.querySelector('i');
            if (icon) {
                icon.className = `fas ${showing ? 'fa-eye' : 'fa-eye-slash'}`;
            }
        });
    }
}
