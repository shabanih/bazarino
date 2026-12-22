
document.addEventListener('DOMContentLoaded', function () {

    // ==============================
    // دریافت عناصر HTML
    // ==============================

    const form = document.getElementById('citySelectionForm');
    const searchInput = document.getElementById('citySearchInput');
    const allIranCheckbox = document.getElementById('allIranCheckbox');

    const cityCheckboxes = document.querySelectorAll('.city-checkbox-input');
    const provinceItems = document.querySelectorAll('.province-item');
    const provinceCheckboxes = document.querySelectorAll('.province-checkbox');

    const clearButton = document.getElementById('clearCitySelection');
    const confirmButton = document.getElementById('cityConfirmBtn');

    const countElement = document.getElementById('selectedCityCount');
    const noResult = document.getElementById('noCityResult');
    const tagsContainer = document.getElementById('selectedCityTags');

    if (!form || !searchInput || !allIranCheckbox || !confirmButton) {
        return;
    }


    // ==============================
    // توابع کمکی
    // ==============================

    function getSelectedCities() {
        return document.querySelectorAll(
            '.city-checkbox-input:checked'
        );
    }


    function getProvinceCheckbox(province) {
        return province.querySelector('.province-checkbox');
    }


    function getProvinceCities(province) {
        return province.querySelectorAll('.city-checkbox-input');
    }


    function toggleProvince(province, open) {

        const toggleButton = province.querySelector('.province-toggle');
        const citiesContainer = province.querySelector('.province-cities');

        if (!citiesContainer) return;

        province.classList.toggle('open', open);

        citiesContainer.hidden = !open;

        if (toggleButton) {
            toggleButton.setAttribute(
                'aria-expanded',
                open ? 'true' : 'false'
            );
        }
    }


    function removeDeletedCityInput(cityId) {

        const input = form.querySelector(
            `input[name="removed_city_ids"][value="${cityId}"]`
        );

        if (input) {
            input.remove();
        }
    }


    function addDeletedCityInput(cityId) {

        const existingInput = form.querySelector(
            `input[name="removed_city_ids"][value="${cityId}"]`
        );

        if (existingInput) return;

        const input = document.createElement('input');

        input.type = 'hidden';
        input.name = 'removed_city_ids';
        input.value = cityId;

        form.appendChild(input);
    }


    // ==============================
    // نمایش شهرهای انتخاب شده
    // ==============================

    function updateSelectedTags() {

        if (!tagsContainer) return;

        tagsContainer.innerHTML = '';

        const selectedCities = getSelectedCities();

        selectedCities.forEach(function (checkbox) {

            const label = checkbox.closest('.city-option');

            if (!label) return;

            const cityNameElement = label.querySelector('span:first-child');

            const cityName = cityNameElement
                ? cityNameElement.textContent.trim()
                : '';

            const tag = document.createElement('span');

            tag.className = 'selected-city-tag';

            const name = document.createElement('span');
            name.textContent = cityName;

            const removeButton = document.createElement('button');

            removeButton.type = 'button';
            removeButton.className = 'remove-city-btn';
            removeButton.innerHTML = '&times;';
            removeButton.setAttribute(
                'aria-label',
                'حذف ' + cityName
            );

            removeButton.addEventListener('click', function () {

                // حذف شهر از انتخاب‌ها
                checkbox.checked = false;

                // ثبت شناسه برای حذف از اطلاعات ذخیره‌شده
                addDeletedCityInput(checkbox.value);

                updateSelection(true);
            });

            tag.appendChild(name);
            tag.appendChild(removeButton);

            tagsContainer.appendChild(tag);
        });
    }


    // ==============================
    // به‌روزرسانی وضعیت انتخاب‌ها
    // ==============================

    function updateSelection(lastCityRemoved = false) {

        const selectedCities = getSelectedCities();
        const selectedCount = selectedCities.length;

        // اگر آخرین شهر حذف شد، کل ایران انتخاب شود
        if (lastCityRemoved && selectedCount === 0) {

            allIranCheckbox.checked = true;

            provinceCheckboxes.forEach(function (checkbox) {
                checkbox.checked = false;
            });

            cityCheckboxes.forEach(function (checkbox) {
                checkbox.checked = false;
                checkbox.disabled = true;
            });

            provinceItems.forEach(function (province) {
                toggleProvince(province, false);
            });
        }

        // در حالت کل ایران، تمام شهرها غیرفعال باشند
        if (allIranCheckbox.checked) {

            cityCheckboxes.forEach(function (checkbox) {
                checkbox.checked = false;
                checkbox.disabled = true;
            });

            provinceCheckboxes.forEach(function (checkbox) {
                checkbox.checked = false;
            });

        } else {

            // شهرهای انتخاب‌شده حتی با برداشتن تیک استان
            // همچنان فعال می‌مانند تا در فرم ارسال شوند.
            provinceItems.forEach(function (province) {

                const provinceCheckbox = getProvinceCheckbox(province);
                const cities = getProvinceCities(province);

                if (!provinceCheckbox) return;

                cities.forEach(function (city) {
                    city.disabled = !provinceCheckbox.checked && !city.checked;
                });

            });
        }

        // تعداد شهرهای انتخاب‌شده
        if (countElement) {
            countElement.textContent = selectedCount;
        }

        // به‌روزرسانی برچسب شهرها
        updateSelectedTags();

        // دکمه تأیید همیشه فعال است
        confirmButton.disabled = false;
    }


    // ==============================
    // باز و بسته شدن استان‌ها
    // ==============================

    provinceItems.forEach(function (province) {

        const toggleButton = province.querySelector('.province-toggle');
        const provinceCheckbox = getProvinceCheckbox(province);

        if (!toggleButton || !provinceCheckbox) return;

        toggleButton.addEventListener('click', function () {

            const isOpen = province.classList.contains('open');

            if (!isOpen) {

                // باز کردن استان
                provinceCheckbox.checked = true;

                // خروج از حالت کل ایران
                allIranCheckbox.checked = false;

                toggleProvince(province, true);

            } else {

                // فقط بستن استان؛ انتخاب‌ها دست‌نخورده می‌مانند
                toggleProvince(province, false);
            }

            updateSelection();
        });


        // تغییر تیک استان
        provinceCheckbox.addEventListener('change', function () {

            if (this.checked) {

                allIranCheckbox.checked = false;

                toggleProvince(province, true);

            } else {

                // شهرهای انتخاب‌شده حذف نمی‌شوند
                toggleProvince(province, false);
            }

            updateSelection();
        });

    });


    // ==============================
    // انتخاب و لغو انتخاب شهرها
    // ==============================

    cityCheckboxes.forEach(function (checkbox) {

        checkbox.addEventListener('change', function () {

            if (this.checked) {

                // خروج از حالت کل ایران
                allIranCheckbox.checked = false;

                // لغو درخواست حذف قبلی این شهر
                removeDeletedCityInput(this.value);

                const province = this.closest('.province-item');

                if (province) {

                    const provinceCheckbox = getProvinceCheckbox(province);

                    if (provinceCheckbox) {
                        provinceCheckbox.checked = true;
                    }

                    toggleProvince(province, true);
                }

            } else {

                // حذف شهرهای انتخاب‌شده فقط از طریق ضربدر انجام می‌شود
                // بنابراین لغو تیک مستقیم را برمی‌گردانیم.
                this.checked = true;
            }

            updateSelection();
        });

    });


    // ==============================
    // انتخاب کل ایران
    // ==============================

    allIranCheckbox.addEventListener('change', function () {

        if (this.checked) {

            // پاک کردن تمام شهرها
            cityCheckboxes.forEach(function (checkbox) {
                checkbox.checked = false;
                checkbox.disabled = true;
            });

            // پاک کردن تیک استان‌ها
            provinceCheckboxes.forEach(function (checkbox) {
                checkbox.checked = false;
            });

            // بستن استان‌ها
            provinceItems.forEach(function (province) {
                toggleProvince(province, false);
            });

        }

        updateSelection();
    });


    // ==============================
    // حذف همه و انتخاب کل ایران
    // ==============================

    if (clearButton) {

        clearButton.addEventListener('click', function () {

            // ثبت حالت کل ایران
            allIranCheckbox.checked = true;

            // حذف انتخاب شهرها
            cityCheckboxes.forEach(function (checkbox) {
                checkbox.checked = false;
                checkbox.disabled = true;
            });

            // حذف تیک استان‌ها
            provinceCheckboxes.forEach(function (checkbox) {
                checkbox.checked = false;
            });

            // بستن استان‌ها
            provinceItems.forEach(function (province) {
                toggleProvince(province, false);
            });

            // پاک کردن جستجو
            searchInput.value = '';

            // نمایش مجدد همه استان‌ها و شهرها
            provinceItems.forEach(function (province) {

                province.classList.remove('d-none');

                province.querySelectorAll('.city-item').forEach(function (city) {
                    city.classList.remove('d-none');
                });

            });

            if (noResult) {
                noResult.classList.add('d-none');
            }

            updateSelection();
        });

    }


    // ==============================
    // جستجوی استان و شهر
    // ==============================

    searchInput.addEventListener('input', function () {

        const searchValue = this.value.trim().toLowerCase();

        let hasResult = false;

        provinceItems.forEach(function (province) {

            const provinceName = province.dataset.province
                ? province.dataset.province.toLowerCase()
                : '';

            const cityItems = province.querySelectorAll('.city-item');

            let provinceHasResult = false;

            const provinceMatches = provinceName.includes(searchValue);

            cityItems.forEach(function (cityItem) {

                const cityName = cityItem.dataset.city
                    ? cityItem.dataset.city.toLowerCase()
                    : '';

                const cityMatches = cityName.includes(searchValue);

                if (searchValue === '' || provinceMatches || cityMatches) {

                    cityItem.classList.remove('d-none');
                    provinceHasResult = true;

                } else {

                    cityItem.classList.add('d-none');
                }

            });

            if (provinceHasResult) {

                province.classList.remove('d-none');
                hasResult = true;

                if (searchValue !== '') {
                    toggleProvince(province, true);
                }

            } else {

                province.classList.add('d-none');
            }

        });

        if (noResult) {
            noResult.classList.toggle('d-none', hasResult);
        }

        // با پاک شدن جستجو، وضعیت باز و بسته بودن استان‌ها
        // به حالت قبلی برمی‌گردد.
        if (searchValue === '') {

            provinceItems.forEach(function (province) {

                const provinceCheckbox = getProvinceCheckbox(province);

                if (provinceCheckbox) {
                    toggleProvince(
                        province,
                        provinceCheckbox.checked
                    );
                }

            });
        }

    });


    // ==============================
    // آماده‌سازی اولیه
    // ==============================

    updateSelection();

});
