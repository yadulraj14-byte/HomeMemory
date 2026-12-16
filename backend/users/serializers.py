from django.contrib.auth.password_validation import validate_password as django_validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.utils import get_md5_hash_password
from .models import User

WRITABLE_PROFILE_FIELDS = {'first_name', 'last_name', 'email', 'phone'}
ALLOWED_REGISTER_FIELDS = {
    'username',
    'first_name',
    'last_name',
    'email',
    'password',
    'phone',
    'family_role',
    'profile_picture',
}
TEXT_REGISTER_FIELDS = {
    'username',
    'first_name',
    'last_name',
    'email',
    'password',
    'phone',
    'family_role',
}


class RegisterSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
        allow_null=False,
    )
    last_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
        allow_null=False,
    )
    email = serializers.EmailField(
        max_length=254,
        required=True,
        allow_blank=False,
        allow_null=False,
    )
    password = serializers.CharField(
        write_only=True,
        required=True,
        allow_blank=False,
        allow_null=False,
        trim_whitespace=False,
    )
    phone = serializers.CharField(
        max_length=15,
        required=False,
        allow_blank=True,
        allow_null=False,
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'password',
            'phone',
            'family_role',
            'profile_picture',
        ]

    def validate_email(self, value):
        normalized = value.strip().lower()
        if not normalized:
            raise serializers.ValidationError('Email address cannot be blank.')
        # Note: serializer-level lookup reduces duplicates without adding a DB migration,
        # though simultaneous concurrent requests remain a race risk without a DB unique index.
        if User.objects.filter(email__iexact=normalized).exists():
            raise serializers.ValidationError('A user with this email address already exists.')
        return normalized

    def validate(self, attrs):
        if not isinstance(self.initial_data, dict):
            raise serializers.ValidationError('Invalid request payload.')

        errors = {}
        for field, value in sorted(self.initial_data.items()):
            if field not in ALLOWED_REGISTER_FIELDS:
                errors[field] = 'This field cannot be set during registration.'
            elif field in TEXT_REGISTER_FIELDS and value is not None and not isinstance(value, str):
                errors[field] = 'Must be a valid string.'

        password = attrs.get('password')
        if isinstance(password, str):
            if not password.strip():
                errors.setdefault('password', []).append('Password cannot be blank or whitespace only.')
            elif 'password' not in errors:
                candidate_user = User(
                    username=attrs.get('username', ''),
                    first_name=attrs.get('first_name', ''),
                    last_name=attrs.get('last_name', ''),
                    email=attrs.get('email', ''),
                )
                try:
                    django_validate_password(password, user=candidate_user)
                except DjangoValidationError as exc:
                    errors['password'] = list(exc.messages)

        if errors:
            raise serializers.ValidationError(errors)

        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            email=validated_data.get('email', ''),
            password=validated_data['password'],
            phone=validated_data.get('phone', ''),
            family_role=validated_data['family_role'],
            family=None,
            is_family_admin=False,
        )

        return user


class ProfileSerializer(serializers.ModelSerializer):
    family = serializers.PrimaryKeyRelatedField(read_only=True)
    family_name = serializers.CharField(
        source='family.name',
        read_only=True,
        allow_null=True,
    )
    first_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
        allow_null=False,
    )
    last_name = serializers.CharField(
        max_length=150,
        required=False,
        allow_blank=True,
        allow_null=False,
    )
    email = serializers.EmailField(
        max_length=254,
        required=False,
        allow_blank=True,
        allow_null=False,
    )
    phone = serializers.CharField(
        max_length=15,
        required=False,
        allow_blank=True,
        allow_null=False,
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'family_role',
            'family',
            'family_name',
            'is_family_admin',
        ]
        read_only_fields = [
            'id',
            'username',
            'family_role',
            'family',
            'family_name',
            'is_family_admin',
        ]

    def validate(self, attrs):
        if not isinstance(self.initial_data, dict):
            raise serializers.ValidationError('Invalid request payload.')

        errors = {}
        for field, value in sorted(self.initial_data.items()):
            if field not in WRITABLE_PROFILE_FIELDS:
                errors[field] = 'This profile field is read-only and cannot be modified.'
            elif value is not None and not isinstance(value, str):
                errors[field] = 'Must be a valid string.'

        if errors:
            raise serializers.ValidationError(errors)

        return attrs


class RevokeAwareTokenRefreshSerializer(TokenRefreshSerializer):
    """Ensure refresh tokens are also rejected after password changes when CHECK_REVOKE_TOKEN is enabled."""

    def validate(self, attrs):
        refresh = self.token_class(attrs['refresh'])
        user_id = refresh.payload.get(api_settings.USER_ID_CLAIM)
        if user_id and api_settings.CHECK_REVOKE_TOKEN:
            user = User.objects.filter(**{api_settings.USER_ID_FIELD: user_id}).first()
            if not user or (
                refresh.get(api_settings.REVOKE_TOKEN_CLAIM)
                != get_md5_hash_password(user.password)
            ):
                raise AuthenticationFailed(
                    "The user's password has been changed.",
                    code='password_changed',
                )
        return super().validate(attrs)
