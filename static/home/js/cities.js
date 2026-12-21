document.addEventListener('DOMContentLoaded', function () {

    const searchInput = document.getElementById('citySearchInput');
    const allIranCheckbox = document.getElementById('allIranCheckbox');
    const cityCheckboxes = document.querySelectorAll('.city-checkbox-input');
    const provinceItems = document.querySelectorAll('.province-item');
    const clearButton = document.getElementById('clearCitySelection');
    const confirmButton = document.getElementById('cityConfirmBtn');
    const countElement = document.getElementById('selectedCityCount');
    const noResult = document.getElementById('noCityResult');

    if (!searchInput || !allIranCheckbox) return;

    function toPersianNumber(number) {
        return String(number).replace(
            /[0-9]/g,
            digit => '۰۱۲۳۴۵۶۷۸۹'[digit]
        );
    }

    function updateSelection() {

        const selectedCount = document.querySelectorAll(
            '.city-checkbox-input:checked'
        ).length;

        const allIran = allIranCheckbox.checked;

        cityCheckboxes.forEach(checkbox => {
            checkbox.disabled = allIran;
        });

        if (allIran) {
            countElement.textContent = 'کل ایران انتخاب شده است';
            confirmButton.disabled = false;
        } else {
            countElement.textContent =
                toPersianNumber(selectedCount) + ' شهر انتخاب شده';

            confirmButton.disabled = selectedCount === 0;
        }
    }


document.addEventListener('click', function (event) {

    const button = event.target.closest('.province-toggle');

    if (!button) return;

    event.preventDefault();

    const province = button.closest('.province-item');

    if (!province) return;

    const isOpen = province.classList.toggle('open');

    button.setAttribute(
        'aria-expanded',
        isOpen ? 'true' : 'false'
    );

});

    // انتخاب شهر
    cityCheckboxes.forEach(checkbox => {

        checkbox.addEventListener('change', function () {

            if (this.checked) {
                allIranCheckbox.checked = false;
            }

            updateSelection();

        });

    });

    // انتخاب کل ایران
    allIranCheckbox.addEventListener('change', function () {

        if (this.checked) {
            cityCheckboxes.forEach(checkbox => {
                checkbox.checked = false;
            });
        }

        updateSelection();

    });

    // حذف همه انتخاب‌ها
    clearButton.addEventListener('click', function () {

        allIranCheckbox.checked = false;

        cityCheckboxes.forEach(checkbox => {
            checkbox.checked = false;
        });

        updateSelection();

    });

    // جستجوی شهرها
    searchInput.addEventListener('input', function () {

        const search = this.value.trim().toLowerCase();

        let visibleCities = 0;

        provinceItems.forEach(province => {

            const cityItems = province.querySelectorAll('.city-item');

            let provinceHasResult = false;

            cityItems.forEach(city => {

                const cityName = city.dataset.city.toLowerCase();

                const matches = cityName.includes(search);

                city.classList.toggle('d-none', !matches);

                if (matches) {
                    provinceHasResult = true;
                    visibleCities++;
                }

            });

            // نمایش استان‌هایی که شهر مطابق جستجو دارند
            province.classList.toggle(
                'd-none',
                !provinceHasResult
            );

            if (search && provinceHasResult) {
                province.classList.add('open');

                province.querySelector('.province-toggle')
                    .setAttribute('aria-expanded', 'true');
            }

        });

        noResult.classList.toggle(
            'd-none',
            visibleCities > 0
        );

    });

    updateSelection();

});