import json
import re
import threading
import uuid
from datetime import timezone

from asgiref.sync import async_to_sync
from django.contrib.auth import login as django_login
from django.contrib.auth import logout as django_logout
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Q
from django.http import Http404
from django.utils import timezone as dj_timezone
from django.utils.translation import gettext as _
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, status, viewsets
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.filters import SearchFilter
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import *



class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.filter(admin=False)
    serializer_class = UserSerializer

    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['id', 'email', 'mobile', 'first_name', 'last_name', 'is_customer', 'email_verified', 'mobile_verified']

    def create(self, request, *args, **kwargs):
        data = request.data
        serializer = UserSerializer(data=data)
        if serializer.is_valid():
            # Save the user instance
            user = serializer.save()
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(serializer.errors)

    def destroy(self, request, pk=None):
        return Response({'msg': _('Delete method is not allowed')}, status=status.HTTP_403_FORBIDDEN)


class UserCheckViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserCheckSerializer
    # permission_classes = [IsAuthenticated]
    # authentication_classes = (TokenAuthentication, )

    def list(self, request, *args, **kwargs):
        mobile = self.request.GET.get('mobile')
        email = self.request.GET.get('email')
        if mobile is not None:
            qs = User.objects.filter(mobile=mobile)
            if qs.exists():
                return Response({'msg': True, 'mobile': mobile})
        elif email is not None:
            qs = User.objects.filter(email=email)
            if qs.exists():
                return Response({'msg': True, 'email': email})
        return Response({'msg': False, 'mobile': mobile})


class UserEncryptedViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserCheckSerializer
    # permission_classes = [IsAuthenticated]
    # authentication_classes = (TokenAuthentication, )

    def list(self, request, *args, **kwargs):
        email = self.request.GET.get('email')
        if email is not None:
            # qs = User.objects.filter(email=email)
            # if qs.exists():
            from accounts import encrypt_decrypt

            en = encrypt_decrypt.encrypt(email)
            return Response({'email': email, 'encrypted': en, 'decrypted': encrypt_decrypt.decrypt(en)})
        return Response({'msg': False, 'email': email})



class DeliveryPartnerViewSet(viewsets.ModelViewSet):
    queryset = LogisticsPartner.objects.select_related('user', 'address').all()
    serializer_class = LogisticsPartnerSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['id', 'user', 'vehicle_type', 'kyc_status', 'online', 'available', 'approved_by_admin']


class LogoutView(APIView):
    authentication_classes = (TokenAuthentication,)

    def post(self, request):
        django_logout(request)
        return Response(status=204)


class DeliveryPartnerRegistrationView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = DeliveryPartnerRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            token, _ = Token.objects.get_or_create(user=user)
            return Response({
                'message': 'Delivery partner registered successfully',
                'user_id': user.id,
                'email': user.email,
                'token': token.key
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DeliveryPartnerLoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = DeliveryPartnerLoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            django_login(request, user)
            token, _ = Token.objects.get_or_create(user=user)
            partner = user.logistics_partner
            return Response({
                'message': 'Login successful',
                'user_id': user.id,
                'email': user.email,
                'token': token.key,
                'delivery_partner_id': partner.id,
                'is_delivery_partner':True,
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    


class PolicyViewsets(viewsets.ModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = PolicySerializer
    queryset = Policy.objects.all()
    lookup_field = 'policy_type'


class AddressViewSet(viewsets.ModelViewSet):
    queryset = Address.objects.all()
    serializer_class = AddressSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['id', 'user', 'city', 'state', 'pincode']


class OTPVerificationViewSet(viewsets.ModelViewSet):
    queryset = OTPVerification.objects.all()
    serializer_class = OTPVerificationSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['id', 'mobile', 'email', 'purpose', 'is_verified']


class LogisticsOrderViewSet(viewsets.ModelViewSet):
    queryset = LogisticsOrder.objects.select_related('user', 'assigned_partner').all()
    serializer_class = LogisticsOrderSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter]
    filterset_fields = ['id', 'user', 'assigned_partner', 'status', 'payment_mode', 'payment_status', 'vehicle_type']
    search_fields = ['order_number', 'pickup_contact_name', 'drop_contact_name', 'pickup_contact_phone', 'drop_contact_phone']


class LiveOrderAssignmentViewSet(viewsets.ModelViewSet):
    queryset = LiveOrderAssignment.objects.select_related('order', 'accepted_by').all()
    serializer_class = LiveOrderAssignmentSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['id', 'order', 'accepted_by']


class DeliveryAssignmentViewSet(viewsets.ModelViewSet):
    queryset = DeliveryAssignment.objects.select_related('assigned_to', 'order').all()
    serializer_class = DeliveryAssignmentSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['id', 'assigned_to', 'order', 'status', 'active']


class FareSettingsViewSet(viewsets.ModelViewSet):
    queryset = FareSettings.objects.all()
    serializer_class = FareSettingsSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['id', 'vehicle_type']


class PartnerPayoutViewSet(viewsets.ModelViewSet):
    queryset = PartnerPayout.objects.select_related('partner', 'order').all()
    serializer_class = PartnerPayoutSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['id', 'partner', 'order', 'status']
