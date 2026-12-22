document.addEventListener('DOMContentLoaded', function () {

    const modal = document.getElementById('neighborhoodModal');

    if (!modal) return;

    const options = modal.querySelectorAll('.neighborhood-option');
    const searchInput = document.getElementById('neighborhoodSearch');

    const selectedInputs = document.getElementById('selectedNeighborhoodInputs');
    const selectedName = document.getElementById('selectedNeighborhoodName');

    const confirmBtn = document.getElementById('confirmNeighborhood');
    const clearBtn = document.getElementById('clearNeighborhood');
    const noResult = document.getElementById('neighborhoodNoResult');

    // دریافت محله‌های انتخاب‌شده از فرم
    let selectedIds = Array.from(
        selectedInputs.querySelectorAll('input[name="neighborhood"]')
    ).map(input => input.value);

    let temporaryIds = [...selectedIds];

    function updateOptions() {

        options.forEach(option => {

            const id = option.dataset.id;

            option.classList.toggle(
                'active',
                id === ''
                    ? temporaryIds.length === 0
                    : temporaryIds.includes(id)
            );

        });
    }

    function updateSelectedDisplay() {

        selectedInputs.innerHTML = '';

        selectedIds.forEach(id => {

            const input = document.createElement('input');

            input.type = 'hidden';
            input.name = 'neighborhood';
            input.value = id;

            selectedInputs.appendChild(input);

        });

        if (selectedIds.length === 0) {

            selectedName.textContent = 'همه محله‌ها';

        } else {

            selectedName.textContent =
                selectedIds.length.toLocaleString('fa-IR') + ' محله';

        }
    }

    // انتخاب و لغو انتخاب محله
    options.forEach(option => {

        option.addEventListener('click', function () {

            const id = this.dataset.id;

            if (id === '') {

                temporaryIds = [];

            } else {

                const index = temporaryIds.indexOf(id);

                if (index > -1) {
                    temporaryIds.splice(index, 1);
                } else {
                    temporaryIds.push(id);
                }

            }

            updateOptions();

        });

    });

    // جستجوی محله
    searchInput.addEventListener('input', function () {

        const query = this.value.trim().toLowerCase();
        let count = 0;

        options.forEach(option => {

            const match = option.textContent.toLowerCase().includes(query);

            option.style.display = match ? 'flex' : 'none';

            if (match) count++;

        });

        noResult.style.display = count === 0 ? 'block' : 'none';

    });

    // تأیید انتخاب‌ها
confirmBtn.addEventListener('click', function (event) {

    event.preventDefault();

    selectedIds = [...temporaryIds];

    updateSelectedDisplay();

    // حذف فوکوس از دکمه تأیید
    document.activeElement.blur();

    // بستن مدال
    modal.classList.remove('show');
    modal.style.display = 'none';
    modal.setAttribute('aria-hidden', 'true');
    modal.removeAttribute('aria-modal');
    modal.removeAttribute('role');

    document.body.classList.remove('modal-open');

    document.querySelectorAll('.modal-backdrop').forEach(function (backdrop) {
        backdrop.remove();
    });

});

    // انصراف
    modal.addEventListener('hidden.bs.modal', function () {

        temporaryIds = [...selectedIds];

        updateOptions();

    });

    // پاک کردن همه محله‌ها
    clearBtn.addEventListener('click', function () {

        selectedIds = [];
        temporaryIds = [];

        updateSelectedDisplay();
        updateOptions();

    });

    // آماده‌سازی مدال
    modal.addEventListener('shown.bs.modal', function () {

        temporaryIds = [...selectedIds];

        searchInput.value = '';

        options.forEach(option => {
            option.style.display = 'flex';
        });

        noResult.style.display = 'none';

        updateOptions();

        searchInput.focus();

    });

    updateSelectedDisplay();
    updateOptions();

});

// -------------------------------------

document.addEventListener('DOMContentLoaded', function () {

    const form = document.getElementById('filterForm');

    if (!form) return;

    let priceTimer = null;

    // ارسال خودکار فرم
    function submitFilters() {
        form.requestSubmit();
    }

    // تغییر وضعیت کالا و زمان انتشار
    form.querySelectorAll(
        'input[type="radio"], select'
    ).forEach(function (element) {

        element.addEventListener('change', function () {
            submitFilters();
        });

    });

    // فیلتر قیمت با تأخیر کوتاه
    form.querySelectorAll(
        'input[name="min_price"], input[name="max_price"]'
    ).forEach(function (input) {

        input.addEventListener('input', function () {

            clearTimeout(priceTimer);

            priceTimer = setTimeout(function () {
                submitFilters();
            }, 800);

        });

    });

    // پاک کردن مستقل فیلترهای قیمت
    document.querySelectorAll('.price-clear-btn').forEach(function (button) {

        button.addEventListener('click', function () {

            const input = document.getElementById(
                this.dataset.clear
            );

            if (!input || !input.value) return;

            input.value = '';
            submitFilters();

        });

    });

    // پاک کردن وضعیت کالا
    const clearCondition = document.getElementById('clearCondition');

    if (clearCondition) {

        clearCondition.addEventListener('click', function () {

            form.querySelectorAll(
                'input[name="condition"]'
            ).forEach(function (radio) {
                radio.checked = false;
            });

            submitFilters();

        });

    }

    // پاک کردن زمان انتشار
    const clearPublishedTime = document.getElementById('clearPublishedTime');

    if (clearPublishedTime) {

        clearPublishedTime.addEventListener('click', function () {

            document.getElementById('publishedTime').value = '';

            submitFilters();

        });

    }

    // پاک کردن محله‌ها
    const clearNeighborhood = document.getElementById('clearNeighborhood');

    if (clearNeighborhood) {

        clearNeighborhood.addEventListener('click', function () {

            document.getElementById(
                'selectedNeighborhoodInputs'
            ).innerHTML = '';

            const name = document.getElementById(
                'selectedNeighborhoodName'
            );

            name.textContent = 'همه محله‌ها';

            submitFilters();

        });

    }

});