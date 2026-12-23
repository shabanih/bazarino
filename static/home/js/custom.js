// تبدیل اعداد انگلیسی به فارسی
function toPersianNumber(number) {
    return String(number).replace(/[0-9]/g, digit =>
        '۰۱۲۳۴۵۶۷۸۹'[digit]
    );
}

// تبدیل اعداد فارسی و عربی به انگلیسی
function toEnglishNumber(number) {
    return String(number)
        .replace(/[۰-۹]/g, digit =>
            '۰۱۲۳۴۵۶۷۸۹'.indexOf(digit)
        )
        .replace(/[٠-٩]/g, digit =>
            '٠١٢٣٤٥٦٧٨٩'.indexOf(digit)
        );
}

function getCookie(name) {
    let cookieValue = null;

    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');

        for (let cookie of cookies) {
            cookie = cookie.trim();

            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(
                    cookie.substring(name.length + 1)
                );
                break;
            }
        }
    }

    return cookieValue;
}


// =====================================
// عناصر HTML
// =====================================

const phoneStep = document.getElementById('phoneStep');
const codeStep = document.getElementById('codeStep');

const phoneInput = document.getElementById('loginPhone');
const codeInput = document.getElementById('loginCode');

const requestOtpBtn = document.getElementById('requestOtpBtn');
const verifyOtpBtn = document.getElementById('verifyOtpBtn');
const backPhoneBtn = document.getElementById('backPhoneBtn');

const loginMessage = document.getElementById('loginMessage');
const displayPhone = document.getElementById('displayPhone');

const editPhoneBtn = document.getElementById('editPhoneBtn');
const resendOtpBtn = document.getElementById('resendOtpBtn');
const resendTimer = document.getElementById('resendTimer');

let resendInterval = null;
let resendSeconds = 60;


// =====================================
// نمایش پیام
// =====================================

function showLoginMessage(message, type = 'danger') {
    loginMessage.className =
        `mt-3 small text-center text-${type}`;

    loginMessage.textContent = message;
}


// =====================================
// اعداد فارسی
// =====================================

function toPersianNumber(number) {
    return String(number).replace(/\d/g, digit =>
        '۰۱۲۳۴۵۶۷۸۹'[digit]
    );
}


// =====================================
// تایمر ارسال مجدد
// =====================================

function startResendTimer() {

    clearInterval(resendInterval);

    resendSeconds = 60;

    resendOtpBtn.disabled = true;

    resendTimer.textContent =
        `${toPersianNumber(resendSeconds)} ثانیه تا ارسال مجدد`;

    resendInterval = setInterval(function () {

        resendSeconds--;

        if (resendSeconds <= 0) {

            clearInterval(resendInterval);

            resendOtpBtn.disabled = false;

            resendTimer.textContent =
                'اکنون می‌توانید کد را مجدداً دریافت کنید.';

            return;
        }

        resendTimer.textContent =
            `${toPersianNumber(resendSeconds)} ثانیه تا ارسال مجدد`;

    }, 1000);
}


// =====================================
// رفتن به مرحله شماره موبایل
// =====================================

function backToPhoneStep() {

    clearInterval(resendInterval);

    codeStep.classList.add('d-none');
    phoneStep.classList.remove('d-none');

    codeInput.value = '';

    resendOtpBtn.disabled = true;

    resendTimer.textContent = '';

    loginMessage.textContent = '';

    phoneInput.focus();
}

phoneInput.addEventListener('input', function () {
    let value = toEnglishNumber(this.value);

    // فقط اعداد و حداکثر ۱۱ رقم
    value = value.replace(/\D/g, '').slice(0, 11);

    this.value = toPersianNumber(value);
});

// =====================================
// مرحله اول: درخواست کد تأیید
// =====================================

requestOtpBtn.addEventListener('click', async function () {

    const phone = toEnglishNumber(phoneInput.value.trim());

    const acceptTerms = document.getElementById('acceptTerms');

    if (!acceptTerms || !acceptTerms.checked) {
        showLoginMessage('لطفاً ابتدا قوانین و مقررات را بپذیرید.');
        return;
    }

    if (!/^09\d{9}$/.test(phone)) {
        showLoginMessage('شماره موبایل معتبر وارد کنید.');
        return;
    }

    requestOtpBtn.disabled = true;
    requestOtpBtn.textContent = 'در حال ارسال...';

    try {

        const response = await fetch('/auth/request-otp/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: new URLSearchParams({
                phone_number: phone
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(
                typeof data.message === 'string'
                    ? data.message
                    : 'ارسال کد انجام نشد.'
            );
        }

        displayPhone.textContent = toPersianNumber(phone);
        displayPhone.dataset.phone = phone;

        phoneStep.classList.add('d-none');
        codeStep.classList.remove('d-none');

        codeInput.value = '';

        showLoginMessage(data.message, 'success');

        codeInput.focus();

        // شروع تایمر ۶۰ ثانیه‌ای
        startResendTimer();

    } catch (error) {

        showLoginMessage(error.message);

    } finally {

        requestOtpBtn.disabled = false;
        requestOtpBtn.textContent = 'دریافت کد تأیید';
    }
});


// =====================================
// مرحله دوم: تأیید کد
// =====================================
codeInput.addEventListener('input', function () {
    let value = toEnglishNumber(this.value);

    // فقط اعداد و حداکثر ۶ رقم
    value = value.replace(/\D/g, '').slice(0, 6);

    this.value = toPersianNumber(value);
});
verifyOtpBtn.addEventListener('click', async function () {

    const code = toEnglishNumber(codeInput.value.trim());

    if (!/^\d{6}$/.test(code)) {
        showLoginMessage('کد تأیید باید ۶ رقم باشد.');
        return;
    }

    verifyOtpBtn.disabled = true;
    verifyOtpBtn.textContent = 'در حال بررسی...';

    try {

        const response = await fetch('/auth/verify-otp/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: new URLSearchParams({
                code: code
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(
                typeof data.message === 'string'
                    ? data.message
                    : 'کد تأیید صحیح نیست.'
            );
        }

        clearInterval(resendInterval);

        showLoginMessage(data.message, 'success');

        window.location.href = data.redirect_url || '/';

    } catch (error) {

        showLoginMessage(error.message);

    } finally {

        verifyOtpBtn.disabled = false;
        verifyOtpBtn.textContent = 'تأیید و ورود';
    }
});


// =====================================
// ویرایش شماره موبایل با آیکون مداد
// =====================================

if (editPhoneBtn) {
    editPhoneBtn.addEventListener('click', function () {
        backToPhoneStep();

        phoneInput.value = toPersianNumber(displayPhone.dataset.phone);
    });
}


// =====================================
// دکمه بازگشت به شماره موبایل
// =====================================

if (backPhoneBtn) {
    backPhoneBtn.addEventListener('click', function () {
        backToPhoneStep();
    });
}


// =====================================
// ارسال مجدد کد تأیید
// =====================================

resendOtpBtn.addEventListener('click', async function () {

    if (resendOtpBtn.disabled) {
        return;
    }

    resendOtpBtn.disabled = true;
    resendOtpBtn.textContent = 'در حال ارسال...';

    try {

        const response = await fetch('/auth/request-otp/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCookie('csrftoken')
            },
            body: new URLSearchParams({
                phone_number: displayPhone.dataset.phone
            })
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(
                typeof data.message === 'string'
                    ? data.message
                    : 'ارسال مجدد کد انجام نشد.'
            );
        }

        codeInput.value = '';

        showLoginMessage(
            'کد تأیید مجدداً ارسال شد.',
            'success'
        );

        // شروع مجدد تایمر
        startResendTimer();

    } catch (error) {

        showLoginMessage(error.message);

        resendOtpBtn.disabled = false;

    } finally {

        resendOtpBtn.textContent = 'ارسال مجدد کد';
    }
});


// =====================================
// ورود با کلید Enter
// =====================================

phoneInput.addEventListener('keydown', function (event) {

    if (event.key === 'Enter') {
        event.preventDefault();
        requestOtpBtn.click();
    }
});

codeInput.addEventListener('keydown', function (event) {

    if (event.key === 'Enter') {
        event.preventDefault();
        verifyOtpBtn.click();
    }
});

// ==========================================

// ==========================================
// خروج از حساب کاربری با تأیید SweetAlert2
// ==========================================

const logoutBtn = document.getElementById('logoutBtn');
const logoutForm = document.getElementById('logoutForm');

if (logoutBtn && logoutForm) {

    logoutBtn.addEventListener('click', function () {

        Swal.fire({
            title: 'خروج از حساب کاربری',
            text: 'آیا مطمئن هستید که می‌خواهید از حساب کاربری خود خارج شوید؟',
            icon: 'question',
            showCancelButton: true,
            confirmButtonText: 'بله، خارج شو',
            cancelButtonText: 'انصراف',
            confirmButtonColor: '#2E3192',
            cancelButtonColor: '#6c757d',
            reverseButtons: true,
            focusCancel: true,
            customClass: {
                popup: 'bazarino-swal'
            }
        }).then((result) => {

            if (result.isConfirmed) {
                logoutForm.submit();
            }

        });

    });

}
    // =============================================
function confirmCloseTicket(event, formId) {

    event.preventDefault();

    Swal.fire({
        title: 'بستن درخواست',
        text: 'آیا از بستن این درخواست مطمئن هستید؟',
        icon: 'warning',
        showCancelButton: true,
        confirmButtonText: 'بله، ببند',
        cancelButtonText: 'انصراف',
        reverseButtons: true
    }).then((result) => {

        if (result.isConfirmed) {
            document.getElementById(formId).submit();
        }

    });

    return false;
}