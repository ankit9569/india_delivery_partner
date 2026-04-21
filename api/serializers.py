from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from rest_framework import exceptions, serializers

from accounts.models import *
from delivery_partner.models import (
    DeliveryAssignment,
    FareSettings,
    LiveOrderAssignment,
    LogisticsOrder,
    LogisticsPartner,
    PartnerPayout,
    VehicleType,
)


class LoginSerializer( serializers.Serializer):
    email = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        email = data.get('email', '')
        password = data.get('password', '')

        if email and password:
            user = authenticate(username=email, password=password)
            if user:
                if user.is_active and user.is_delivery_partner:
                    data['user'] = user
                else:
                    msg = 'User is not active or not a delivery partner'
                    raise exceptions.ValidationError(msg)
            else:
                try:
                    check = User.objects.get(email=email)
                    msg = 'Password is incorrect for {}'.format(check.email)
                    raise exceptions.ValidationError(msg)
                except User.DoesNotExist:
                    msg = 'this email not registered with us'
                    raise exceptions.ValidationError(msg)
        else:
            msg = 'Must provide username and password both'
            raise exceptions.ValidationError(msg)
        return data


class DeliveryPartnerRegistrationSerializer(serializers.Serializer):
    # User fields
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    first_name = serializers.CharField()
    last_name = serializers.CharField()
    mobile = serializers.CharField(max_length=10)
    gender = serializers.ChoiceField(choices=User.GENDER_CHOICES, required=False)
    date_of_birth = serializers.DateField(required=False)

    # Address fields (assuming we need to create address)
    address_line_1 = serializers.CharField()
    address_line_2 = serializers.CharField(required=False)
    city = serializers.CharField()
    state = serializers.CharField()
    pincode = serializers.CharField(max_length=6)

    # LogisticsPartner fields
    vehicle_type = serializers.ChoiceField(choices=VehicleType.choices, default=VehicleType.BIKE)
    vehicle_number = serializers.CharField(required=False)
    vehicle_model = serializers.CharField(required=False)
    aadhar_number = serializers.CharField(max_length=12, required=False)
    pan_number = serializers.CharField(max_length=10, required=False)
    licence_number = serializers.CharField(max_length=20, required=False)

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_mobile(self, value):
        if User.objects.filter(mobile=value).exists():
            raise serializers.ValidationError("A user with this mobile number already exists.")
        return value

    def create(self, validated_data):
        # Extract address data
        address_data = {
            'address_line_1': validated_data.pop('address_line_1'),
            'address_line_2': validated_data.pop('address_line_2', ''),
            'city': validated_data.pop('city'),
            'state': validated_data.pop('state'),
            'pincode': validated_data.pop('pincode'),
        }

        # Extract logistics partner data
        partner_data = {
            'vehicle_type': validated_data.pop('vehicle_type'),
            'vehicle_number': validated_data.pop('vehicle_number', None),
            'vehicle_model': validated_data.pop('vehicle_model', None),
            'aadhar_number': validated_data.pop('aadhar_number', None),
            'pan_number': validated_data.pop('pan_number', None),
            'licence_number': validated_data.pop('licence_number', None),
        }

        # Create user
        user = User.objects.create_delivery_partner(
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            mobile=validated_data['mobile'],
            gender=validated_data.get('gender'),
            date_of_birth=validated_data.get('date_of_birth'),
        )

        # Create address
        address = Address.objects.create(
            user=user,
            is_delivery_address=True,
            **address_data
        )

        # Create logistics partner
        partner = LogisticsPartner.objects.create(
            user=user,
            address=address,
            **partner_data
        )

        return user


class DeliveryPartnerLoginSerializer(serializers.Serializer):
    email = serializers.CharField()
    password = serializers.CharField()

    def validate(self, data):
        email = data.get('email', '')
        password = data.get('password', '')

        if email and password:
            user = authenticate(username=email, password=password)
            if user:
                if user.is_active and user.is_delivery_partner:
                    data['user'] = user
                else:
                    msg = 'User is not active or not a delivery partner'
                    raise exceptions.ValidationError(msg)
            else:
                try:
                    check = User.objects.get(email=email)
                    msg = 'Password is incorrect for {}'.format(check.email)
                    raise exceptions.ValidationError(msg)
                except User.DoesNotExist:
                    msg = 'This email is not registered with us'
                    raise exceptions.ValidationError(msg)
        else:
            msg = 'Must provide email and password both'
            raise exceptions.ValidationError(msg)
        return data



class UserSerializer(serializers.ModelSerializer):
    def create(self, validated_data):
        validated_data['password'] = make_password(validated_data['password'])
        return super(UserSerializer, self).create(validated_data)

    def update(self, instance, validated_data):
        if validated_data.get('password') == instance.password or validated_data.get('password') is None:
            return super(UserSerializer, self).update(instance, validated_data)
        else:
            validated_data['password'] = make_password(validated_data.get('password', instance.password))
            return super(UserSerializer, self).update(instance, validated_data)

    class Meta:
        model = User
        fields = '__all__'
        # depth = 1


class UserCheckSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['mobile']




class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = '__all__'
        # depth = 1


class LogisticsPartnerSerializer(serializers.ModelSerializer):
    class Meta:
        model = LogisticsPartner
        fields = '__all__'
        depth=1



class PolicySerializer(serializers.ModelSerializer):
    class Meta:
        model = Policy
        fields = ['id', 'name', 'policy_type', 'content', 'version', 'updated_at']


class OTPVerificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = OTPVerification
        fields = '__all__'


class LogisticsOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = LogisticsOrder
        fields = '__all__'


class LiveOrderAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = LiveOrderAssignment
        fields = '__all__'


class DeliveryAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeliveryAssignment
        fields = '__all__'


class FareSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = FareSettings
        fields = '__all__'


class PartnerPayoutSerializer(serializers.ModelSerializer):
    class Meta:
        model = PartnerPayout
        fields = '__all__'