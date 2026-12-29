document.addEventListener('DOMContentLoaded', function () {

    const sidebar = document.getElementById('adminSidebar');
    const toggle = document.getElementById('sidebarToggle');
    const overlay = document.getElementById('sidebarOverlay');

    function openSidebar() {
        sidebar.classList.add('show');
        overlay.classList.add('show');
        document.body.style.overflow = 'hidden';
    }

    function closeSidebar() {
        sidebar.classList.remove('show');
        overlay.classList.remove('show');
        document.body.style.overflow = '';
    }

    toggle.addEventListener('click', function () {
        if (sidebar.classList.contains('show')) {
            closeSidebar();
        } else {
            openSidebar();
        }
    });

    overlay.addEventListener('click', closeSidebar);

    document.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') {
            closeSidebar();
        }
    });

});


document.querySelectorAll('.edit-category-btn').forEach(button => {

    button.addEventListener('click', function () {

        document.getElementById('editCategoryForm').action =
            this.dataset.url;

        document.getElementById('editCategoryName').value =
            this.dataset.name;

        document.getElementById('editCategorySlug').value =
            this.dataset.slug;

        document.getElementById('editCategoryParent').value =
            this.dataset.parent;

        document.getElementById('editCategoryDescription').value =
            this.dataset.description;

        document.getElementById('editCategoryIcon').value =
            this.dataset.icon;

        document.getElementById('editCategorySort').value =
            this.dataset.sort;

    });

});

document.querySelectorAll('.edit-attribute-btn').forEach(button => {

    button.addEventListener('click', function () {

        const attributeId = this.dataset.id;

        // تنظیم آدرس فرم ویرایش
  document.getElementById('editAttributeForm').action =
    this.dataset.editUrl;

        // پر کردن اطلاعات ویژگی
        document.getElementById('editAttributeName').value = this.dataset.name;
        document.getElementById('editAttributeKey').value = this.dataset.key;
        document.getElementById('editAttributeType').value = this.dataset.type;
        document.getElementById('editAttributeUnit').value = this.dataset.unit;
        document.getElementById('editAttributeHelpText').value = this.dataset.helpText;
        document.getElementById('editAttributeSortOrder').value = this.dataset.sortOrder;

        // وضعیت چک‌باکس‌ها
        document.getElementById('editAttributeRequired').checked =
            this.dataset.required === 'true';

        document.getElementById('editAttributeFilterable').checked =
            this.dataset.filterable === 'true';

        document.getElementById('editAttributeSearchable').checked =
            this.dataset.searchable === 'true';

        document.getElementById('editAttributeActive').checked =
            this.dataset.active === 'true';

        // نمایش مودال
        const modal = new bootstrap.Modal(
            document.getElementById('editAttributeModal')
        );

        modal.show();
    });

});