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

    // const acceptTerms = document.getElementById('acceptTerms');
    //
    // if (!acceptTerms || !acceptTerms.checked) {
    //     showLoginMessage('لطفاً ابتدا قوانین و مقررات را بپذیرید.');
    //     return;
    // }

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

// ======================

function moveSimilarListings(direction) {
    const slider = document.getElementById('similarSlider');

    if (!slider) return;

    const slide = slider.querySelector('.similar-slide');

    if (!slide) return;

    const gap = 16;
    const amount = slide.offsetWidth + gap;

    slider.scrollBy({
        left: direction === 'left' ? -amount : amount,
        behavior: 'smooth'
    });
}

// ------------------------------------
const galleryImages = JSON.parse(
    document.getElementById('listing-images-data')?.textContent || '[]'
);

let currentGalleryIndex = 0;

function openGallery(index) {

    if (!galleryImages.length) return;

    currentGalleryIndex = index;

    const lightbox = document.getElementById('galleryLightbox');

    lightbox.classList.add('active');

    showLightboxImage();

    document.body.style.overflow = 'hidden';
}

function showLightboxImage() {

    const image = galleryImages[currentGalleryIndex];

    document.getElementById('lightboxImage').src = image.url;
    document.getElementById('lightboxImage').alt = image.alt || '';

    document.getElementById('lightboxCounter').textContent =
        `${currentGalleryIndex + 1} / ${galleryImages.length}`;
}

function changeGalleryImage(direction) {

    if (!galleryImages.length) return;

    currentGalleryIndex =
        (currentGalleryIndex + direction + galleryImages.length)
        % galleryImages.length;

    showLightboxImage();
}

function closeGallery() {

    document.getElementById('galleryLightbox')
        .classList.remove('active');

    document.body.style.overflow = '';
}

document.addEventListener('keydown', function (event) {

    const lightbox = document.getElementById('galleryLightbox');

    if (!lightbox.classList.contains('active')) return;

    if (event.key === 'Escape') {
        closeGallery();
    }

    if (event.key === 'ArrowRight') {
        changeGalleryImage(-1);
    }

    if (event.key === 'ArrowLeft') {
        changeGalleryImage(1);
    }
});

// ------------------------------
function shareListing() {
    const url = window.location.href;

    if (navigator.share) {
        navigator.share({
            title: document.title,
            url: url
        });
    } else {
        navigator.clipboard.writeText(url).then(() => {
            alert('لینک آگهی کپی شد.');
        });
    }
}

document.getElementById('favoriteBtn')?.addEventListener('click', function () {

    const button = this;
    const url = button.dataset.url;

    fetch(url, {
        method: 'POST',
        headers: {
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]')?.value,
            'X-Requested-With': 'XMLHttpRequest'
        }
    })
        .then(response => {
            if (response.status === 401 || response.redirected) {
                window.location.href = '/accounts/login/';
                return null;
            }
            return response.json();
        })
        .then(data => {
            if (!data || !data.success) return;

            button.classList.toggle('active', data.is_favorite);

            button.querySelector('i').className = data.is_favorite
                ? 'bi bi-bookmark-fill'
                : 'bi bi-bookmark';
        })
        .catch(error => console.error('Favorite error:', error));

});

// =======================
document.getElementById('chatSearch')?.addEventListener('input', function () {
    const value = this.value.trim().toLowerCase();

    document.querySelectorAll('.chat-conversation-item').forEach(item => {
        item.style.display = item.dataset.search.toLowerCase().includes(value)
            ? 'flex'
            : 'none';
    });
});

// =============================
// پیام‌های آماده چت
document.querySelectorAll('.chat-quick-messages button').forEach(button => {

    button.addEventListener('click', function () {

        const message = this.dataset.message;
        const form = document.querySelector('.chat-send-form');

        if (!form) return;

        const textarea = form.querySelector('textarea');

        if (!textarea) return;

        textarea.value = message;

        form.requestSubmit();

    });

});


// انتخاب فایل چت
const chatFile = document.getElementById('chatFile');
const fileNameBox = document.getElementById('selectedFileName');

if (chatFile && fileNameBox) {

    chatFile.addEventListener('change', function () {

        if (this.files.length > 0) {

            fileNameBox.textContent =
                'فایل انتخاب‌شده: ' + this.files[0].name;

        } else {

            fileNameBox.textContent = '';

        }

    });

}

// ----------------------


document.addEventListener('DOMContentLoaded', function () {

    let locationMap = null;

    const locationModal = document.getElementById('locationModal');
    const mapContainer = document.getElementById('listingLocationMap');
    const coordinatesText = document.getElementById('selectedMapCoordinates');

    const latitudeInput = document.getElementById('listingLatitude');
    const longitudeInput = document.getElementById('listingLongitude');

    const provinceInput = document.getElementById('id_province');
    const cityInput = document.getElementById('id_city');
    const neighborhoodInput = document.getElementById('id_neighborhood');

    const confirmButton = document.getElementById('confirmLocation');
    const selectedLocation = document.getElementById('selectedLocation');
    const locationError = document.getElementById('locationModalError');

    if (!locationModal || !mapContainer) return;


    // یکسان‌سازی نام استان، شهر و محله
    function normalize(value) {
        return (value || '')
            .trim()
            .replace(/^استان\s+/, '')
            .replace(/\s+/g, ' ')
            .replace(/ي/g, 'ی')
            .replace(/ك/g, 'ک');
    }


    // انتخاب گزینه از Select
    function findOption(selectElement, text) {

        if (!selectElement || !text) return null;

        const target = normalize(text);

        return Array.from(selectElement.options).find(option => {
            return normalize(option.textContent) === target;
        }) || null;
    }


    // انتخاب استان و شهر


async function setLocationByNeshan(data) {

    const normalize = value => (value || '')
        .trim()
        .replace(/^استان\s+/, '')
        .replace(/\s+/g, ' ')
        .replace(/ي/g, 'ی')
        .replace(/ك/g, 'ک');

    // خواندن اطلاعات JSON
    const cities = JSON.parse(
        document.getElementById('cities-data').textContent
    );

    const neighborhoods = JSON.parse(
        document.getElementById('neighborhoods-data').textContent
    );

    // پیدا کردن استان از Select اصلی
    const provinceOption = Array.from(provinceInput.options).find(
        option => normalize(option.textContent) === normalize(data.state)
    );

    if (!provinceOption) {
        throw new Error('استان پیدا نشد: ' + data.state);
    }

    const provinceId = provinceOption.value;

    // پیدا کردن شهر در JSON
    const cityItem = cities.find(item =>
        String(item.province_id) === String(provinceId) &&
        normalize(item.name) === normalize(data.city)
    );

    if (!cityItem) {
        throw new Error('شهر در اطلاعات JSON پیدا نشد: ' + data.city);
    }

    // پیدا کردن محله
    const neighborhoodItem = neighborhoods.find(item =>
        String(item.city_id) === String(cityItem.id) &&
        normalize(item.name) === normalize(data.neighbourhood)
    );

    // ثبت استان
    provinceInput.value = provinceId;

    // ساخت گزینه شهر در Select اصلی
    cityInput.innerHTML = '';

    const cityOption = document.createElement('option');
    cityOption.value = cityItem.id;
    cityOption.textContent = cityItem.name;

    cityInput.appendChild(cityOption);
    cityInput.value = cityItem.id;

    // ساخت گزینه محله در Select اصلی
    neighborhoodInput.innerHTML = '';

    if (neighborhoodItem) {

        const neighborhoodOption = document.createElement('option');

        neighborhoodOption.value = neighborhoodItem.id;
        neighborhoodOption.textContent = neighborhoodItem.name;

        neighborhoodInput.appendChild(neighborhoodOption);

        neighborhoodInput.value = neighborhoodItem.id;

    } else {
        neighborhoodInput.value = '';
    }

    // اعلام تغییر مقادیر
    provinceInput.dispatchEvent(
        new Event('change', { bubbles: true })
    );

    cityInput.dispatchEvent(
        new Event('change', { bubbles: true })
    );

    neighborhoodInput.dispatchEvent(
        new Event('change', { bubbles: true })
    );
}




    // باز شدن مدال نقشه
    locationModal.addEventListener('shown.bs.modal', function () {

        if (!locationMap) {

            const neshanApiKey = mapContainer.dataset.apiKey;

            if (!neshanApiKey) {
                console.error('Neshan API Key is missing.');
                return;
            }

            let initialCenter = [51.391228, 35.700790];

            if (longitudeInput?.value && latitudeInput?.value) {
                initialCenter = [
                    parseFloat(longitudeInput.value),
                    parseFloat(latitudeInput.value)
                ];
            }

            locationMap = new maplibregl.Map({
                container: 'listingLocationMap',
                style: 'https://static.neshan.org/sdk/maplibre/styles/light.json',
                center: initialCenter,
                zoom: 13,
                apiKey: neshanApiKey
            });

            locationMap.on('load', updateCoordinates);

            locationMap.on('moveend', updateCoordinates);
        }

        requestAnimationFrame(function () {

            if (locationMap) {
                locationMap.resize();
                updateCoordinates();
            }

        });

    });


    // نمایش مختصات مرکز نقشه
    function updateCoordinates() {

        if (!locationMap || !coordinatesText) return;

        const center = locationMap.getCenter();

        coordinatesText.textContent =
            'عرض جغرافیایی: ' + center.lat.toFixed(6) +
            ' | طول جغرافیایی: ' + center.lng.toFixed(6);
    }


    // تأیید موقعیت
    if (confirmButton) {

        confirmButton.addEventListener('click', async function () {

            if (!locationMap) return;

            const center = locationMap.getCenter();

            const latitude = center.lat.toFixed(6);
            const longitude = center.lng.toFixed(6);

            try {

                confirmButton.disabled = true;
                confirmButton.textContent = 'در حال دریافت آدرس...';

                if (locationError) {
                    locationError.textContent = '';
                }

                // درخواست Reverse Geocoding
                const params = new URLSearchParams({
                    lat: latitude,
                    lng: longitude
                });

                const response = await fetch(
                    `/api/reverse-geocode/?${params.toString()}`
                );

                const data = await response.json();
                console.log('Neighborhood from Neshan:', data.neighbourhood);

                if (!response.ok || data.status !== 'OK') {
                    throw new Error(
                        data.message || 'دریافت آدرس ناموفق بود.'
                    );
                }


                // انتخاب استان و شهر
                await setLocationByNeshan(data);


                // ذخیره مختصات
                latitudeInput.value = latitude;
                longitudeInput.value = longitude;


                // نمایش آدرس
                if (selectedLocation) {

                const addressParts = [
                    (data.state || '').replace(/^استان\s*/, ''),
                    data.city,
                    data.route_name
                ].filter(Boolean);

                selectedLocation.textContent =
                    addressParts.join('، ') || 'موقعیت انتخاب شد';
                }

                console.log('Neshan response:', data);
                // بستن مدال
                const modalInstance =
                    bootstrap.Modal.getInstance(locationModal);

                if (modalInstance) {
                    modalInstance.hide();
                }

            } catch (error) {

                console.error('Reverse Geocoding Error:', error);

                if (locationError) {
                    locationError.textContent =
                        error.message || 'خطا در دریافت آدرس';
                }

            } finally {

                confirmButton.disabled = false;
                confirmButton.textContent = 'تأیید موقعیت';

            }

        });

    }


    // دکمه‌های زوم
    document.getElementById('zoomIn')?.addEventListener('click', function () {

        if (locationMap) {
            locationMap.zoomIn();
        }

    });

    document.getElementById('zoomOut')?.addEventListener('click', function () {

        if (locationMap) {
            locationMap.zoomOut();
        }

    });

});


// دکمه بزرگ‌نمایی
document.getElementById('zoomIn')?.addEventListener('click', function () {
    if (locationMap) {
        locationMap.zoomIn();
    }
});

// دکمه کوچک‌نمایی
document.getElementById('zoomOut')?.addEventListener('click', function () {
    if (locationMap) {
        locationMap.zoomOut();
    }
});

// =====================================
// نقشه موقعیت آگهی در صفحه جزئیات
// =====================================

document.addEventListener('DOMContentLoaded', function () {

    const mapContainer = document.getElementById('listingDetailMap');

    if (!mapContainer) return;

    const latitude = parseFloat(mapContainer.dataset.latitude);
    const longitude = parseFloat(mapContainer.dataset.longitude);
    const neshanApiKey = mapContainer.dataset.apiKey;

    if (
        !Number.isFinite(latitude) ||
        !Number.isFinite(longitude) ||
        !neshanApiKey
    ) {
        console.error('Listing map coordinates or API key are missing.');
        return;
    }

    const listingMap = new maplibregl.Map({
        container: 'listingDetailMap',
        style: 'https://static.neshan.org/sdk/maplibre/styles/light.json',
        center: [longitude, latitude],
        zoom: 15,
        apiKey: neshanApiKey
    });


    new maplibregl.Marker({
        color: '#ED1C24'
    })
        .setLngLat([longitude, latitude])
        .addTo(listingMap);

    listingMap.addControl(
        new maplibregl.NavigationControl(),
        'top-left'
    );

});