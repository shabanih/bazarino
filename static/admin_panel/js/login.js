
document.addEventListener('DOMContentLoaded', function () {

    const passwordInput = document.getElementById('password1');
    const toggleButton = document.getElementById('togglePassword');

    toggleButton.addEventListener('click', function () {

        const isPassword = passwordInput.type === 'password';

        passwordInput.type = isPassword ? 'text' : 'password';

        toggleButton.innerHTML = isPassword
            ? '<i class="bi bi-eye-slash"></i>'
            : '<i class="bi bi-eye"></i>';

    });

});
