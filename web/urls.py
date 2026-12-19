from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path(
        'category/<str:slug>/',
        views.category_detail,
        name='category_detail'
    ),
]