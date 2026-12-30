
document.addEventListener('DOMContentLoaded', function () {

    const categoriesData = document.getElementById('categories-data');
    const categoryModal = document.getElementById('categoryModal');
    const categoryList = document.getElementById('categoryList');
    const categoryBreadcrumb = document.getElementById('categoryBreadcrumb');
    const categorySelect = document.getElementById('id_category');
    const selectedCategory = document.getElementById('selectedCategory');

    const attributesContainer = document.getElementById(
        'dynamicAttributesContainer'
    );

    if (!categoriesData || !categoryModal || !categoryList) return;

    const categories = JSON.parse(categoriesData.textContent);

    let categoryPath = [];

    function loadCategoryAttributes(categoryId) {
        if (!attributesContainer) return;

        attributesContainer.innerHTML = `
            <div class="listing-panel mb-3 text-center">
                <div class="spinner-border spinner-border-sm text-primary"></div>
                <span class="ms-2">در حال دریافت ویژگی‌ها...</span>
            </div>
        `;

        const url = new URL(
            attributesContainer.dataset.url,
            window.location.origin
        );

        url.searchParams.set('category_id', categoryId);

        fetch(url)
            .then(response => {
                if (!response.ok) {
                    throw new Error('خطا در دریافت ویژگی‌ها');
                }
                return response.text();
            })
            .then(html => {
                attributesContainer.innerHTML = html;
            })
            .catch(error => {
                console.error(error);

                attributesContainer.innerHTML = `
                    <div class="alert alert-danger">
                        دریافت ویژگی‌های دسته‌بندی با خطا مواجه شد.
                    </div>
                `;
            });
    }

    function renderCategories(parentId = null) {

        categoryList.innerHTML = '';

        const children = categories.filter(item => {
            if (parentId === null) {
                return item.parent_id === null;
            }

            return Number(item.parent_id) === Number(parentId);
        });

        if (!children.length) {
            categoryList.innerHTML =
                '<p class="text-muted small">زیرمجموعه‌ای وجود ندارد.</p>';
            return;
        }

        children.forEach(item => {

            const hasChildren = categories.some(child =>
                Number(child.parent_id) === Number(item.id)
            );

            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'category-item';

            const name = document.createElement('span');
            name.textContent = item.name;

            const icon = document.createElement('i');
            icon.className = hasChildren
                ? 'bi bi-chevron-left'
                : 'bi bi-check2';

            button.appendChild(name);
            button.appendChild(icon);

            button.addEventListener('click', function () {

                if (hasChildren) {
                    categoryPath.push(item);
                    renderCategories(item.id);
                    renderBreadcrumb();
                    return;
                }

                categorySelect.value = item.id;

                const fullPath = [...categoryPath, item]
                    .map(category => category.name)
                    .join(' ← ');

                selectedCategory.textContent = fullPath;

                loadCategoryAttributes(item.id);

                bootstrap.Modal
                    .getOrCreateInstance(categoryModal)
                    .hide();
            });

            categoryList.appendChild(button);
        });
    }

    function renderBreadcrumb() {

        categoryBreadcrumb.innerHTML = '';

        const rootButton = document.createElement('button');
        rootButton.type = 'button';
        rootButton.className = 'btn btn-sm btn-light';
        rootButton.textContent = 'همه دسته‌ها';

        rootButton.addEventListener('click', function () {
            categoryPath = [];
            renderCategories();
            renderBreadcrumb();
        });

        categoryBreadcrumb.appendChild(rootButton);

        categoryPath.forEach((item, index) => {

            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'btn btn-sm btn-light';
            button.textContent = item.name;

            button.addEventListener('click', function () {
                categoryPath = categoryPath.slice(0, index + 1);
                renderCategories(item.id);
                renderBreadcrumb();
            });

            categoryBreadcrumb.appendChild(button);
        });
    }

    categoryModal.addEventListener('show.bs.modal', function () {
        categoryPath = [];
        renderCategories();
        renderBreadcrumb();
    });

    if (categorySelect && categorySelect.value) {
        const selectedOption = categorySelect.options[
            categorySelect.selectedIndex
        ];

        if (selectedOption && selectedCategory) {
            selectedCategory.textContent = selectedOption.text;
        }
    }

});


// -----------------------------

document.addEventListener('DOMContentLoaded', function () {

    const imageInput = document.getElementById('id_images');
    const imagePreview = document.getElementById('imagePreview');

    if (!imageInput || !imagePreview) return;

    let selectedFiles = [];

    imageInput.addEventListener('change', function () {

        selectedFiles = Array.from(this.files);

        if (selectedFiles.length > 8) {
            alert('حداکثر ۸ تصویر می‌توانید انتخاب کنید.');
            selectedFiles = selectedFiles.slice(0, 8);
        }

        renderImages();
    });

    function renderImages() {

        imagePreview.innerHTML = '';

        if (!selectedFiles.length) {
            imagePreview.innerHTML = `
                <div class="col-12">
                    <div class="empty-preview">
                        هنوز تصویری انتخاب نشده است.
                    </div>
                </div>
            `;
            return;
        }

        selectedFiles.forEach(function (file, index) {

            if (!file.type.startsWith('image/')) return;

            const col = document.createElement('div');
            col.className = 'col-6 col-md-3 image-preview-item';

            const img = document.createElement('img');
            img.src = URL.createObjectURL(file);

            const removeButton = document.createElement('button');
            removeButton.type = 'button';
            removeButton.className = 'remove-preview';
            removeButton.innerHTML = '<i class="bi bi-x"></i>';

            removeButton.addEventListener('click', function () {

                selectedFiles.splice(index, 1);

                const dataTransfer = new DataTransfer();

                selectedFiles.forEach(file => {
                    dataTransfer.items.add(file);
                });

                imageInput.files = dataTransfer.files;

                renderImages();
            });

            col.appendChild(img);
            col.appendChild(removeButton);

            imagePreview.appendChild(col);
        });

        const dataTransfer = new DataTransfer();

        selectedFiles.forEach(file => {
            dataTransfer.items.add(file);
        });

        imageInput.files = dataTransfer.files;
    }

});
