from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import viewsets

router = DefaultRouter()
router.register(r'users', viewsets.UserViewSet, basename='users')
router.register(r'user-check', viewsets.UserCheckViewSet, basename='user-check')
router.register(r'user-encrypted', viewsets.UserEncryptedViewSet, basename='user-encrypted')
router.register(r'delivery-partners', viewsets.DeliveryPartnerViewSet, basename='delivery-partners')
router.register(r'addresses', viewsets.AddressViewSet, basename='addresses')
router.register(r'otp-verifications', viewsets.OTPVerificationViewSet, basename='otp-verifications')
router.register(r'logistics-orders', viewsets.LogisticsOrderViewSet, basename='logistics-orders')
router.register(r'live-order-assignments', viewsets.LiveOrderAssignmentViewSet, basename='live-order-assignments')
router.register(r'delivery-assignments', viewsets.DeliveryAssignmentViewSet, basename='delivery-assignments')
router.register(r'fare-settings', viewsets.FareSettingsViewSet, basename='fare-settings')
router.register(r'partner-payouts', viewsets.PartnerPayoutViewSet, basename='partner-payouts')
router.register(r'policies', viewsets.PolicyViewsets, basename='policies')

urlpatterns = [
    path('', include(router.urls)),

    # Delivery Partner APIs
    path('delivery-partner/signup/', viewsets.DeliveryPartnerRegistrationView.as_view(), name='delivery-partner-signup'),
    path('delivery-partner/login/', viewsets.DeliveryPartnerLoginView.as_view(), name='delivery-partner-login'),
]