from django.db.models import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.views.decorators.http import require_POST

from apps.locations.models import Province, City, Neighborhood

from .views import is_admin


@user_passes_test(is_admin, login_url='login_admin')
def admin_provinces(request):
    provinces = Province.objects.all().order_by('name')

    context = {
        'provinces': provinces,
        'total_count': provinces.count(),
        'active_count': provinces.filter(is_active=True).count(),
        'inactive_count': provinces.filter(is_active=False).count(),
    }

    return render(
        request,
        'provinces.html',
        context
    )


@user_passes_test(is_admin, login_url='login_admin')
def add_province(request):
    if request.method == 'POST':

        name = request.POST.get('name', '').strip()

        if not name:
            messages.error(request, 'نام استان الزامی است.')
            return redirect('admin_provinces')

        if Province.objects.filter(name=name).exists():
            messages.error(request, 'این استان قبلاً ثبت شده است.')
            return redirect('admin_provinces')

        Province.objects.create(name=name)

        messages.success(request, 'استان با موفقیت اضافه شد.')
        return redirect('admin_provinces')

    return redirect('admin_provinces')


@user_passes_test(is_admin, login_url='login_admin')
@require_POST
def toggle_province_status(request, province_id):
    province = get_object_or_404(
        Province,
        pk=province_id
    )

    province.is_active = not province.is_active
    province.save(update_fields=['is_active'])

    messages.success(
        request,
        'وضعیت استان با موفقیت تغییر کرد.'
    )

    return redirect('admin_provinces')


@user_passes_test(is_admin, login_url='login_admin')
@require_POST
def edit_province(request, province_id):
    province = get_object_or_404(
        Province,
        pk=province_id
    )

    name = request.POST.get('name', '').strip()

    if not name:
        messages.error(request, 'نام استان الزامی است.')
        return redirect('admin_provinces')

    if Province.objects.filter(
        name=name
    ).exclude(pk=province.id).exists():
        messages.error(request, 'این استان قبلاً ثبت شده است.')
        return redirect('admin_provinces')

    province.name = name
    province.save(update_fields=['name'])

    messages.success(request, 'استان با موفقیت ویرایش شد.')

    return redirect('admin_provinces')


@user_passes_test(is_admin, login_url='login_admin')
def admin_cities(request, province_id):
    province = get_object_or_404(
        Province,
        pk=province_id
    )

    cities = City.objects.filter(
        province=province
    ).order_by('name')

    context = {
        'province': province,
        'cities': cities,
        'total_count': cities.count(),
        'active_count': cities.filter(is_active=True).count(),
        'inactive_count': cities.filter(is_active=False).count(),
    }

    return render(
        request,
        'cities.html',
        context
    )


@user_passes_test(is_admin, login_url='login_admin')
def add_city(request, province_id):
    province = get_object_or_404(
        Province,
        pk=province_id
    )

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()

        if not name:
            messages.error(request, 'نام شهر الزامی است.')
            return redirect('admin_cities', province_id=province.id)

        if City.objects.filter(
                province=province,
                name=name
        ).exists():
            messages.error(
                request,
                'این شهر قبلاً در این استان ثبت شده است.'
            )
            return redirect('admin_cities', province_id=province.id)

        City.objects.create(
            province=province,
            name=name
        )

        messages.success(request, 'شهر با موفقیت اضافه شد.')

    return redirect('admin_cities', province_id=province.id)


@user_passes_test(is_admin, login_url='login_admin')
@require_POST
def edit_city(request, city_id):
    city = get_object_or_404(
        City,
        pk=city_id
    )

    name = request.POST.get('name', '').strip()

    if not name:
        messages.error(request, 'نام شهر الزامی است.')
        return redirect(
            'admin_cities',
            province_id=city.province_id
        )

    if City.objects.filter(
        province=city.province,
        name=name
    ).exclude(pk=city.id).exists():
        messages.error(request, 'این شهر قبلاً در این استان ثبت شده است.')
        return redirect(
            'admin_cities',
            province_id=city.province_id
        )

    city.name = name
    city.save(update_fields=['name'])

    messages.success(request, 'شهر با موفقیت ویرایش شد.')

    return redirect(
        'admin_cities',
        province_id=city.province_id
    )


@user_passes_test(is_admin, login_url='login_admin')
@require_POST
def toggle_city_status(request, city_id):
    city = get_object_or_404(
        City,
        pk=city_id
    )

    city.is_active = not city.is_active
    city.save(update_fields=['is_active'])

    messages.success(
        request,
        'وضعیت شهر با موفقیت تغییر کرد.'
    )

    return redirect(
        'admin_cities',
        province_id=city.province_id
    )


@user_passes_test(is_admin, login_url='login_admin')
def admin_neighborhoods(request, city_id):
    city = get_object_or_404(City, pk=city_id)

    neighborhoods = Neighborhood.objects.filter(
        city=city
    ).order_by('name')

    context = {
        'city': city,
        'neighborhoods': neighborhoods,
        'total_count': neighborhoods.count(),
        'active_count': neighborhoods.filter(is_active=True).count(),
        'inactive_count': neighborhoods.filter(is_active=False).count(),
    }

    return render(
        request,
        'neighborhoods.html',
        context
    )


@user_passes_test(is_admin, login_url='login_admin')
def add_neighborhood(request, city_id):
    city = get_object_or_404(City, pk=city_id)

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()

        if not name:
            messages.error(request, 'نام محله الزامی است.')
            return redirect('admin_neighborhoods', city_id=city.id)

        if Neighborhood.objects.filter(
                city=city,
                name=name
        ).exists():
            messages.error(request, 'این محله قبلاً در این شهر ثبت شده است.')
            return redirect('admin_neighborhoods', city_id=city.id)

        Neighborhood.objects.create(
            city=city,
            name=name
        )

        messages.success(request, 'محله با موفقیت اضافه شد.')

    return redirect('admin_neighborhoods', city_id=city.id)


@user_passes_test(is_admin, login_url='login_admin')
@require_POST
def toggle_neighborhood_status(request, neighborhood_id):
    neighborhood = get_object_or_404(
        Neighborhood,
        pk=neighborhood_id
    )

    neighborhood.is_active = not neighborhood.is_active

    neighborhood.save(update_fields=['is_active'])

    messages.success(request, 'وضعیت محله با موفقیت تغییر کرد.')

    return redirect(
        'admin_neighborhoods',
        city_id=neighborhood.city_id
    )


@user_passes_test(is_admin, login_url='login_admin')
@require_POST
def edit_neighborhood(request, neighborhood_id):
    neighborhood = get_object_or_404(
        Neighborhood,
        pk=neighborhood_id
    )

    name = request.POST.get('name', '').strip()

    if not name:
        messages.error(request, 'نام محله الزامی است.')
        return redirect(
            'admin_neighborhoods',
            city_id=neighborhood.city_id
        )

    if Neighborhood.objects.filter(
            city_id=neighborhood.city_id,
            name=name
    ).exclude(pk=neighborhood.id).exists():
        messages.error(request, 'این نام قبلاً در این شهر ثبت شده است.')
        return redirect(
            'admin_neighborhoods',
            city_id=neighborhood.city_id
        )

    neighborhood.name = name
    neighborhood.save(update_fields=['name'])

    messages.success(request, 'محله با موفقیت ویرایش شد.')

    return redirect(
        'admin_neighborhoods',
        city_id=neighborhood.city_id
    )


@user_passes_test(is_admin, login_url='login_admin')
@require_POST
def delete_neighborhood(request, neighborhood_id):
    neighborhood = get_object_or_404(
        Neighborhood,
        pk=neighborhood_id
    )

    city_id = neighborhood.city_id

    if neighborhood.listings.exists():
        messages.error(
            request,
            'این محله در آگهی‌ها استفاده شده است و امکان حذف آن وجود ندارد. می‌توانید آن را غیرفعال کنید.'
        )
        return redirect(
            'admin_neighborhoods',
            city_id=city_id
        )

    neighborhood.delete()

    messages.success(request, 'محله با موفقیت حذف شد.')

    return redirect(
        'admin_neighborhoods',
        city_id=city_id
    )
