// document.addEventListener('DOMContentLoaded', function () {
//
//     // داده‌های دسته بندی
//     const categories = JSON.parse(
//         document.getElementById('categories-data').textContent
//     );
//
//     const categorySelect = document.getElementById('id_category');
//     const categoryList = document.getElementById('categoryList');
//     const categoryBreadcrumb = document.getElementById('categoryBreadcrumb');
//     const selectedCategory = document.getElementById('selectedCategory');
//
//     let categoryPath = [];
//
//
//     function renderCategories(parentId = null) {
//
//         categoryList.innerHTML = '';
//
//        const children = categories.filter(function (item) {
//     if (parentId === null) {
//         return item.parent_id === null;
//     }
//
//     return Number(item.parent_id) === Number(parentId);
// });
//
//         if (!children.length) {
//             categoryList.innerHTML =
//                 '<p class="text-muted small">زیرمجموعه‌ای وجود ندارد.</p>';
//             return;
//         }
//
//         children.forEach(function (item) {
//
//           const hasChildren = categories.some(function (child) {
//     return Number(child.parent_id) === Number(item.id);
// });
//
//             const button = document.createElement('button');
//
//             button.type = 'button';
//             button.className = 'category-item';
//
//             const name = document.createElement('span');
//             name.textContent = item.name;
//
//             const icon = document.createElement('i');
//             icon.className = hasChildren
//                 ? 'bi bi-chevron-left'
//                 : 'bi bi-check2';
//
//             button.appendChild(name);
//             button.appendChild(icon);
//
//             button.addEventListener('click', function () {
//
//                 if (hasChildren) {
//
//                     categoryPath.push(item);
//
//                     renderCategories(item.id);
//                     renderBreadcrumb();
//
//                 } else {
//
//                  categorySelect.value = item.id;
//
//                 const fullPath = [...categoryPath, item]
//                     .map(category => category.name)
//                     .join(' ← ');
//
//                 selectedCategory.textContent = fullPath;
//
//                 // دریافت ویژگی‌های دسته انتخاب‌شده
//                 loadCategoryAttributes(item.id);
//
//                 const categoryModalElement = document.getElementById('categoryModal');
//
//                 const categoryModalInstance =
//                     bootstrap.Modal.getOrCreateInstance(categoryModalElement);
//
//                 categoryModalInstance.hide();
//
//                 }
//
//             });
//             // loadCategoryAttributes(item.id);
//
//             categoryList.appendChild(button);
//
//         });
//
//     }
//
//
//     function renderBreadcrumb() {
//
//         categoryBreadcrumb.innerHTML = '';
//
//         const rootButton = document.createElement('button');
//
//         rootButton.type = 'button';
//         rootButton.className = 'btn btn-sm btn-light';
//         rootButton.textContent = 'همه دسته‌ها';
//
//         rootButton.addEventListener('click', function () {
//             categoryPath = [];
//             renderCategories();
//             renderBreadcrumb();
//         });
//
//         categoryBreadcrumb.appendChild(rootButton);
//
//         categoryPath.forEach(function (item, index) {
//
//             const button = document.createElement('button');
//
//             button.type = 'button';
//             button.className = 'btn btn-sm btn-light';
//             button.textContent = item.name;
//
//             button.addEventListener('click', function () {
//
//                 categoryPath = categoryPath.slice(0, index + 1);
//
//                 renderCategories(item.id);
//                 renderBreadcrumb();
//
//             });
//
//             categoryBreadcrumb.appendChild(button);
//
//         });
//
//     }
//
//
//     document.getElementById('categoryModal').addEventListener(
//         'show.bs.modal',
//         function () {
//
//             categoryPath = [];
//             renderCategories();
//             renderBreadcrumb();
//
//         }
//     );
//
//
//     // اطلاعات اولیه دسته انتخاب شده بعد از خطای فرم
//     if (categorySelect && categorySelect.value) {
//
//         const selectedOption = categorySelect.options[
//             categorySelect.selectedIndex
//         ];
//
//         if (selectedOption) {
//             selectedCategory.textContent = selectedOption.text;
//         }
//
//     }
//
//
//     // اطلاعات مکان
//     const cities = JSON.parse(
//         document.getElementById('cities-data').textContent
//     );
//
//     const neighborhoods = JSON.parse(
//         document.getElementById('neighborhoods-data').textContent
//     );
//
//     const provinceSelect = document.getElementById('id_province');
//     const citySelect = document.getElementById('id_city');
//     const neighborhoodSelect = document.getElementById('id_neighborhood');
//
//     const modalProvince = document.getElementById('modalProvince');
//     const modalCity = document.getElementById('modalCity');
//     const modalNeighborhood = document.getElementById('modalNeighborhood');
//
//     const selectedLocation = document.getElementById('selectedLocation');
//
//
//     function fillSelect(select, items, placeholder, valueField, parentField, parentId) {
//
//         select.innerHTML = '';
//
//         const firstOption = document.createElement('option');
//         firstOption.value = '';
//         firstOption.textContent = placeholder;
//
//         select.appendChild(firstOption);
//
//         items
//             .filter(item => item[parentField] == parentId)
//             .forEach(function (item) {
//
//                 const option = document.createElement('option');
//
//                 option.value = item.id;
//                 option.textContent = item.name;
//
//                 select.appendChild(option);
//
//             });
//
//     }
//
//
//     function updateCities() {
//
//         const provinceId = modalProvince.value;
//
//         fillSelect(
//             modalCity,
//             cities,
//             'انتخاب شهر',
//             'id',
//             'province_id',
//             provinceId
//         );
//
//         modalCity.disabled = !provinceId;
//
//         updateNeighborhoods();
//
//     }
//
//
//     function updateNeighborhoods() {
//
//         const cityId = modalCity.value;
//
//         fillSelect(
//             modalNeighborhood,
//             neighborhoods,
//             'انتخاب محله (اختیاری)',
//             'id',
//             'city_id',
//             cityId
//         );
//
//         modalNeighborhood.disabled = !cityId;
//
//     }
//
//
//     modalProvince.addEventListener('change', updateCities);
//     modalCity.addEventListener('change', updateNeighborhoods);
//
//
//     document.getElementById('locationModal').addEventListener(
//         'show.bs.modal',
//         function () {
//
//             modalProvince.value = provinceSelect.value;
//
//             updateCities();
//
//             modalCity.value = citySelect.value;
//
//             updateNeighborhoods();
//
//             modalNeighborhood.value = neighborhoodSelect.value;
//
//         }
//     );
//
//
//     document.getElementById('confirmLocation').addEventListener(
//         'click',
//         function () {
//
//             const provinceId = modalProvince.value;
//             const cityId = modalCity.value;
//             const neighborhoodId = modalNeighborhood.value;
//
//             const error = document.getElementById('locationModalError');
//
//             if (!provinceId || !cityId) {
//
//                 error.textContent = 'لطفاً استان و شهر را انتخاب کنید.';
//                 return;
//
//             }
//
//             provinceSelect.value = provinceId;
//
//             citySelect.innerHTML = '';
//
//             const cityOption = document.createElement('option');
//             cityOption.value = cityId;
//             cityOption.textContent =
//                 modalCity.options[modalCity.selectedIndex].text;
//
//             citySelect.appendChild(cityOption);
//             citySelect.value = cityId;
//
//
//             neighborhoodSelect.innerHTML = '';
//
//             if (neighborhoodId) {
//
//                 const neighborhoodOption = document.createElement('option');
//
//                 neighborhoodOption.value = neighborhoodId;
//                 neighborhoodOption.textContent =
//                     modalNeighborhood.options[
//                         modalNeighborhood.selectedIndex
//                     ].text;
//
//                 neighborhoodSelect.appendChild(neighborhoodOption);
//
//             }
//
//             neighborhoodSelect.value = neighborhoodId;
//
//
//             selectedLocation.textContent =
//                 modalProvince.options[modalProvince.selectedIndex].text
//                 + '، '
//                 + modalCity.options[modalCity.selectedIndex].text
//                 + (
//                     neighborhoodId
//                     ? '، ' + modalNeighborhood.options[
//                         modalNeighborhood.selectedIndex
//                     ].text
//                     : ''
//                 );
//
//           document.getElementById('locationModalError').textContent = '';
//
//        const modalElement = document.getElementById('locationModal');
//
// const modalInstance =
//     bootstrap.Modal.getOrCreateInstance(modalElement);
//
// modalElement.addEventListener('hide.bs.modal', function () {
//     if (modalElement.contains(document.activeElement)) {
//         document.activeElement.blur();
//     }
// }, { once: true });
//
// modalInstance.hide();
//
//         }
//     );
//
//
//     // نمایش قیمت برای آگهی رایگان یا فروش
//     const transactionType = document.getElementById('id_transaction_type');
//     const priceField = document.getElementById('priceField');
//
//   function updatePrice() {
//
//     if (!transactionType || !priceField) return;
//
//     const isFree = transactionType.value === 'free';
//
//     priceField.style.display = isFree ? 'none' : '';
//
//     if (isFree) {
//         if (priceInput) priceInput.value = '';
//         if (negotiableInput) negotiableInput.checked = false;
//     }
// }
//
//     transactionType.addEventListener('change', updatePrice);
//     updatePrice();
//
//     const attributesContainer = document.getElementById(
//     'dynamicAttributesContainer'
// );
//
// function loadCategoryAttributes(categoryId) {
//
//     if (!attributesContainer) return;
//
//     attributesContainer.innerHTML = `
//         <div class="listing-panel mb-3 text-center">
//             <div class="spinner-border spinner-border-sm text-primary"></div>
//             <span class="ms-2">در حال دریافت ویژگی‌ها...</span>
//         </div>
//     `;
//
//     const url = new URL(
//         attributesContainer.dataset.url,
//         window.location.origin
//     );
//
//     url.searchParams.set('category_id', categoryId);
//
//     fetch(url)
//         .then(response => {
//             if (!response.ok) {
//                 throw new Error('خطا در دریافت ویژگی‌ها');
//             }
//             return response.text();
//         })
//         .then(html => {
//             attributesContainer.innerHTML = html;
//         })
//         .catch(error => {
//             console.error(error);
//
//             attributesContainer.innerHTML = `
//                 <div class="alert alert-danger">
//                     دریافت ویژگی‌های دسته‌بندی با خطا مواجه شد.
//                 </div>
//             `;
//         });
// }
//
//
//     // پیش نمایش و حذف تصاویر
//     const imageInput = document.getElementById('id_images');
//     const imagePreview = document.getElementById('imagePreview');
//
//     if (imageInput) {
//
//         let selectedFiles = [];
//
//         imageInput.addEventListener('change', function () {
//
//             selectedFiles = Array.from(this.files);
//
//             if (selectedFiles.length > 8) {
//
//                 alert('حداکثر ۸ تصویر می‌توانید انتخاب کنید.');
//
//                 selectedFiles = selectedFiles.slice(0, 8);
//
//             }
//
//             renderImages();
//
//         });
//
//
//         function renderImages() {
//
//             imagePreview.innerHTML = '';
//
//             if (!selectedFiles.length) {
//
//                 imagePreview.innerHTML = `
//                     <div class="col-12">
//                         <div class="empty-preview">
//                             هنوز تصویری انتخاب نشده است.
//                         </div>
//                     </div>
//                 `;
//
//                 return;
//
//             }
//
//             selectedFiles.forEach(function (file, index) {
//
//                 if (!file.type.startsWith('image/')) {
//                     return;
//                 }
//
//                 const col = document.createElement('div');
//
//                 col.className = 'col-6 col-md-3 image-preview-item';
//
//                 const img = document.createElement('img');
//                 img.src = URL.createObjectURL(file);
//
//                 const removeButton = document.createElement('button');
//
//                 removeButton.type = 'button';
//                 removeButton.className = 'remove-preview';
//                 removeButton.innerHTML = '<i class="bi bi-x"></i>';
//
//                 removeButton.addEventListener('click', function () {
//
//                     selectedFiles.splice(index, 1);
//
//                     const dataTransfer = new DataTransfer();
//
//                     selectedFiles.forEach(file => {
//                         dataTransfer.items.add(file);
//                     });
//
//                     imageInput.files = dataTransfer.files;
//
//                     renderImages();
//
//                 });
//
//                 col.appendChild(img);
//                 col.appendChild(removeButton);
//
//                 imagePreview.appendChild(col);
//
//             });
//
//             const dataTransfer = new DataTransfer();
//
//             selectedFiles.forEach(file => {
//                 dataTransfer.items.add(file);
//             });
//
//             imageInput.files = dataTransfer.files;
//
//         }
//
//     }
//
//
//     // نمایش موقعیت قبلی در صورت خطای اعتبارسنجی
//     if (provinceSelect.value && citySelect.value) {
//
//         const provinceOption =
//             provinceSelect.options[provinceSelect.selectedIndex];
//
//         const cityOption =
//             citySelect.options[citySelect.selectedIndex];
//
//         const neighborhoodOption =
//             neighborhoodSelect.selectedIndex >= 0
//             ? neighborhoodSelect.options[neighborhoodSelect.selectedIndex]
//             : null;
//
//         selectedLocation.textContent =
//             (provinceOption ? provinceOption.text : '')
//             + '، '
//             + (cityOption ? cityOption.text : '')
//             + (
//                 neighborhoodSelect.value && neighborhoodOption
//                 ? '، ' + neighborhoodOption.text
//                 : ''
//             );
//
//     }
//
// });