
from django.urls import path
from .views import RegisterView, LoginView, ProfileView, VerifyOTPView, RequestOTPView, LogoutView, \
    ChangePhoneRequestView, ChangePhoneVerifyView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),

    path('otp/request/', RequestOTPView.as_view(), name='otp-request'),
    path('otp/verify/', VerifyOTPView.as_view(), name='otp-verify'),
    path('profile/', ProfileView.as_view(), name='profile'),

    path('logout/', LogoutView.as_view(), name='logout'),

    path(
        'change-phone/request/',
        ChangePhoneRequestView.as_view(),
        name='change-phone-request'
    ),
    path(
        'change-phone/verify/',
        ChangePhoneVerifyView.as_view(),
        name='change-phone-verify'
    ),


]
