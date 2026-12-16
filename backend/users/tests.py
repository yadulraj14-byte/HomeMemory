from datetime import timedelta
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from family.models import Family
from .models import User


class RegistrationTests(APITestCase):
    def setUp(self):
        self.existing_family = Family.objects.create(name='Existing Family')
        self.existing_user = User.objects.create_user(
            username='existing_member',
            email='existing@example.com',
            password='StrongPassword123!',
            family=self.existing_family,
            family_role='father',
            is_family_admin=True,
        )

    def test_successful_registration_hashes_password_excludes_it_and_allows_login(self):
        payload = {
            'username': 'new_home_member',
            'first_name': 'Meera',
            'last_name': 'Nair',
            'email': '  Meera.Nair@Example.COM ',
            'password': 'StrongPassword123!',
            'phone': '+91 9876543210',
            'family_role': 'daughter',
        }
        res = self.client.post('/api/register/', payload, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertNotIn('password', res.data)
        self.assertNotIn('profile_picture', res.data)
        self.assertEqual(res.data['email'], 'meera.nair@example.com')

        created_user = User.objects.get(username='new_home_member')
        self.assertIsNone(created_user.family)
        self.assertFalse(created_user.is_family_admin)
        self.assertFalse(created_user.is_staff)
        self.assertFalse(created_user.is_superuser)
        self.assertEqual(created_user.family_role, 'daughter')
        self.assertEqual(created_user.email, 'meera.nair@example.com')
        self.assertNotEqual(created_user.password, 'StrongPassword123!')
        self.assertTrue(created_user.check_password('StrongPassword123!'))

        login_res = self.client.post(
            '/api/login/',
            {'username': 'new_home_member', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn('access', login_res.data)
        self.assertIn('refresh', login_res.data)

    def test_duplicate_username_rejected(self):
        initial_count = User.objects.count()
        res = self.client.post(
            '/api/register/',
            {
                'username': 'existing_member',
                'email': 'another@example.com',
                'password': 'StrongPassword123!',
                'family_role': 'son',
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('username', res.data)
        self.assertEqual(User.objects.count(), initial_count)

    def test_email_missing_null_blank_whitespace_invalid_and_duplicate_rejected(self):
        initial_count = User.objects.count()

        invalid_email_payloads = [
            {'username': 'no_email_user', 'password': 'StrongPassword123!', 'family_role': 'son'},
            {'username': 'null_email_user', 'email': None, 'password': 'StrongPassword123!', 'family_role': 'son'},
            {'username': 'blank_email_user', 'email': '', 'password': 'StrongPassword123!', 'family_role': 'son'},
            {'username': 'ws_email_user', 'email': '   ', 'password': 'StrongPassword123!', 'family_role': 'son'},
            {'username': 'bad_email_user', 'email': 'not-an-email', 'password': 'StrongPassword123!', 'family_role': 'son'},
            {'username': 'dup_email_exact', 'email': 'existing@example.com', 'password': 'StrongPassword123!', 'family_role': 'son'},
            {'username': 'dup_email_case', 'email': 'EXISTING@EXAMPLE.COM', 'password': 'StrongPassword123!', 'family_role': 'son'},
        ]
        for payload in invalid_email_payloads:
            res = self.client.post('/api/register/', payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn('email', res.data)

        self.assertEqual(User.objects.count(), initial_count)

    def test_weak_and_whitespace_passwords_rejected_by_django_validators(self):
        initial_count = User.objects.count()

        weak_cases = [
            # MinimumLengthValidator (< 8 chars)
            ('pw_short', 'Short1!', 'pw_short@example.com', 'First', 'Last'),
            # NumericPasswordValidator (entirely numeric)
            ('pw_numeric', '1234567890', 'pw_numeric@example.com', 'First', 'Last'),
            # CommonPasswordValidator
            ('pw_common', 'password', 'pw_common@example.com', 'First', 'Last'),
            # UserAttributeSimilarityValidator (too similar to username)
            ('kiran_home99', 'kiran_home99', 'kiran@example.com', 'Kiran', 'Patel'),
            # Whitespace-only
            ('pw_whitespace', '        ', 'pw_ws@example.com', 'First', 'Last'),
            # Blank
            ('pw_empty', '', 'pw_empty@example.com', 'First', 'Last'),
        ]
        for username, password, email, first_name, last_name in weak_cases:
            res = self.client.post(
                '/api/register/',
                {
                    'username': username,
                    'first_name': first_name,
                    'last_name': last_name,
                    'email': email,
                    'password': password,
                    'family_role': 'son',
                },
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn('password', res.data)

        self.assertEqual(User.objects.count(), initial_count)

    def test_required_fields_and_invalid_role_rejected(self):
        missing_cases = [
            {'email': 'a@example.com', 'password': 'StrongPassword123!', 'family_role': 'son'},
            {'username': 'no_pass_user', 'email': 'b@example.com', 'family_role': 'son'},
            {'username': 'no_role_user', 'email': 'c@example.com', 'password': 'StrongPassword123!'},
            {
                'username': 'bad_role_user',
                'email': 'd@example.com',
                'password': 'StrongPassword123!',
                'family_role': 'invalid_role',
            },
        ]
        for payload in missing_cases:
            res = self.client.post('/api/register/', payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_registration_ignores_malformed_expired_and_invalid_authorization_headers(self):
        expired_access = AccessToken.for_user(self.existing_user)
        expired_access.set_exp(
            from_time=timezone.now(),
            lifetime=timedelta(seconds=-30),
        )
        invalid_headers = [
            ('reg_malformed_hdr', 'reg_malformed@example.com', 'Bearer malformed.token.value'),
            ('reg_expired_hdr', 'reg_expired@example.com', f'Bearer {expired_access}'),
            ('reg_invalid_scheme', 'reg_scheme@example.com', 'Token invalid_token_123'),
        ]
        for username, email, auth_header in invalid_headers:
            self.client.credentials(HTTP_AUTHORIZATION=auth_header)
            res = self.client.post(
                '/api/register/',
                {
                    'username': username,
                    'email': email,
                    'password': 'StrongPassword123!',
                    'family_role': 'mother',
                },
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_201_CREATED)
            user = User.objects.get(username=username)
            self.assertIsNone(user.family)
            self.assertFalse(user.is_family_admin)

        self.client.credentials()

    def test_protected_fields_rejected_individually_and_atomically_when_mixed(self):
        initial_count = User.objects.count()
        protected_extras = [
            {'family': self.existing_family.id},
            {'is_family_admin': True},
            {'is_staff': True},
            {'is_superuser': True},
            {'groups': [1]},
            {'user_permissions': [1]},
            {'is_active': False},
            {'password_confirmation': 'StrongPassword123!'},
            {'id': 9999},
        ]
        for idx, extra in enumerate(protected_extras):
            payload = {
                'username': f'prot_attempt_{idx}',
                'email': f'prot_{idx}@example.com',
                'password': 'StrongPassword123!',
                'family_role': 'son',
                **extra,
            }
            res = self.client.post('/api/register/', payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        mixed_res = self.client.post(
            '/api/register/',
            {
                'username': 'should_not_exist',
                'first_name': 'Valid',
                'email': 'should_not_exist@example.com',
                'password': 'StrongPassword123!',
                'family_role': 'daughter',
                'family': self.existing_family.id,
                'is_family_admin': True,
            },
            format='json',
        )
        self.assertEqual(mixed_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.filter(username='should_not_exist').exists())
        self.assertEqual(User.objects.count(), initial_count)

    def test_invalid_non_string_types_and_null_text_fields_rejected(self):
        initial_count = User.objects.count()
        base = {
            'username': 'type_check_user',
            'email': 'typecheck@example.com',
            'password': 'StrongPassword123!',
            'family_role': 'son',
        }
        invalid_overrides = [
            {'username': 12345},
            {'username': ['bad']},
            {'first_name': None},
            {'first_name': {'nested': True}},
            {'last_name': True},
            {'phone': 9876543210},
            {'phone': ['9876543210']},
            {'password': 12345678},
            {'email': ['a@example.com']},
            {'family_role': 1},
        ]
        for override in invalid_overrides:
            payload = {**base, **override}
            res = self.client.post('/api/register/', payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(User.objects.count(), initial_count)

    def test_unsupported_profile_picture_json_field_rejected(self):
        initial_count = User.objects.count()
        for value in ('avatar.png', None):
            res = self.client.post(
                '/api/register/',
                {
                    'username': 'pic_json_user',
                    'email': 'picjson@example.com',
                    'password': 'StrongPassword123!',
                    'family_role': 'son',
                    'profile_picture': value,
                },
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertIn('profile_picture', res.data)
            self.assertEqual(
                [str(err) for err in res.data['profile_picture']],
                ['This field cannot be set during registration.'],
            )

        self.assertFalse(User.objects.filter(username='pic_json_user').exists())
        self.assertEqual(User.objects.count(), initial_count)

    def test_multipart_profile_picture_upload_rejected(self):
        initial_count = User.objects.count()
        buffer = io.BytesIO()
        Image.new('RGB', (4, 4), color='blue').save(buffer, format='PNG')
        upload = SimpleUploadedFile(
            'avatar.png',
            buffer.getvalue(),
            content_type='image/png',
        )

        res = self.client.post(
            '/api/register/',
            {
                'username': 'pic_multipart_user',
                'email': 'picmultipart@example.com',
                'password': 'StrongPassword123!',
                'family_role': 'daughter',
                'profile_picture': upload,
            },
            format='multipart',
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('profile_picture', res.data)
        self.assertEqual(
            [str(err) for err in res.data['profile_picture']],
            ['This field cannot be set during registration.'],
        )
        self.assertFalse(User.objects.filter(username='pic_multipart_user').exists())
        self.assertEqual(User.objects.count(), initial_count)


class LoginTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='login_user',
            email='login_user@example.com',
            password='StrongPassword123!',
            family_role='mother',
        )
        self.inactive_user = User.objects.create_user(
            username='disabled_user',
            email='disabled@example.com',
            password='StrongPassword123!',
            family_role='son',
            is_active=False,
        )

    def test_valid_credentials_return_access_and_refresh_tokens(self):
        res = self.client.post(
            '/api/login/',
            {'username': 'login_user', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertTrue(res.data.get('access'))
        self.assertTrue(res.data.get('refresh'))

    def test_incorrect_password_rejected_with_401(self):
        res = self.client.post(
            '/api/login/',
            {'username': 'login_user', 'password': 'WrongPassword999!'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unknown_username_rejected_with_401(self):
        res = self.client.post(
            '/api/login/',
            {'username': 'nonexistent_user', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_inactive_user_rejected_with_401(self):
        res = self.client.post(
            '/api/login/',
            {'username': 'disabled_user', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_missing_credentials_rejected_with_400(self):
        for payload in [{}, {'username': 'login_user'}, {'password': 'StrongPassword123!'}]:
            res = self.client.post('/api/login/', payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)


class JWTAuthenticationAndRefreshTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='jwt_user',
            email='jwt_user@example.com',
            password='StrongPassword123!',
            family_role='father',
        )

    def test_valid_refresh_token_returns_new_access_token_usable_for_profile(self):
        login_res = self.client.post(
            '/api/login/',
            {'username': 'jwt_user', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)

        refresh_res = self.client.post(
            '/api/token/refresh/',
            {'refresh': login_res.data['refresh']},
            format='json',
        )
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)
        new_access = refresh_res.data.get('access')
        self.assertTrue(new_access)

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {new_access}')
        profile_res = self.client.get('/api/profile/')
        self.assertEqual(profile_res.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_res.data['username'], 'jwt_user')

    def test_invalid_malformed_and_expired_refresh_tokens_return_401(self):
        expired_refresh = RefreshToken.for_user(self.user)
        expired_refresh.set_exp(
            from_time=timezone.now(),
            lifetime=timedelta(seconds=-30),
        )

        for token in ['not-a-jwt-token', 'bad.jwt.parts', str(expired_refresh)]:
            res = self.client.post(
                '/api/token/refresh/',
                {'refresh': token},
                format='json',
            )
            self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_missing_refresh_field_returns_400(self):
        res = self.client.post('/api/token/refresh/', {}, format='json')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_access_token_rejected_as_refresh_token(self):
        access = str(AccessToken.for_user(self.user))
        res = self.client.post('/api/token/refresh/', {'refresh': access}, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_bearer_auth_accepts_valid_and_rejects_missing_malformed_expired_and_refresh(self):
        self.client.credentials()
        self.assertEqual(self.client.get('/api/profile/').status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(HTTP_AUTHORIZATION='Bearer malformed.token.value')
        self.assertEqual(self.client.get('/api/profile/').status_code, status.HTTP_401_UNAUTHORIZED)

        expired_access = AccessToken.for_user(self.user)
        expired_access.set_exp(
            from_time=timezone.now(),
            lifetime=timedelta(seconds=-30),
        )
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {expired_access}')
        self.assertEqual(self.client.get('/api/profile/').status_code, status.HTTP_401_UNAUTHORIZED)

        refresh_token = str(RefreshToken.for_user(self.user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {refresh_token}')
        self.assertEqual(self.client.get('/api/profile/').status_code, status.HTTP_401_UNAUTHORIZED)

        valid_access = str(AccessToken.for_user(self.user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {valid_access}')
        res = self.client.get('/api/profile/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['id'], self.user.id)


class LogoutAndSessionRevocationTests(APITestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(
            username='logout_user_a',
            email='logout_a@example.com',
            password='StrongPassword123!',
            family_role='father',
        )
        self.user_b = User.objects.create_user(
            username='logout_user_b',
            email='logout_b@example.com',
            password='StrongPassword123!',
            family_role='mother',
        )

    def _login(self, username, password='StrongPassword123!'):
        res = self.client.post(
            '/api/login/',
            {'username': username, 'password': password},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        return res.data['access'], res.data['refresh']

    def test_authenticated_logout_blacklists_refresh_token_and_blocks_reuse(self):
        access, refresh = self._login('logout_user_a')

        # Refresh works and rotation stays disabled prior to logout
        pre_refresh = self.client.post('/api/token/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(pre_refresh.status_code, status.HTTP_200_OK)
        self.assertIn('access', pre_refresh.data)
        self.assertNotIn('refresh', pre_refresh.data)

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        logout_res = self.client.post('/api/logout/', {'refresh': refresh}, format='json')
        self.assertEqual(logout_res.status_code, status.HTTP_200_OK)
        self.assertEqual(logout_res.data['message'], 'Logged out successfully.')

        self.client.credentials()
        reused_res = self.client.post('/api/token/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(reused_res.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')
        second_logout = self.client.post('/api/logout/', {'refresh': refresh}, format='json')
        self.assertEqual(second_logout.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertNotIn(refresh, str(second_logout.data))

    def test_unauthenticated_logout_rejected_with_401(self):
        _, refresh = self._login('logout_user_a')
        self.client.credentials()
        res = self.client.post('/api/logout/', {'refresh': refresh}, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Token must remain un-blacklisted after rejected unauthenticated call
        refresh_res = self.client.post('/api/token/refresh/', {'refresh': refresh}, format='json')
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)

    def test_logout_rejects_missing_invalid_expired_and_access_tokens_without_leaking(self):
        access, _ = self._login('logout_user_a')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

        expired_refresh = RefreshToken.for_user(self.user_a)
        expired_refresh.set_exp(
            from_time=timezone.now(),
            lifetime=timedelta(seconds=-30),
        )

        invalid_payloads = [
            {},
            {'refresh': None},
            {'refresh': ''},
            {'refresh': '   '},
            {'refresh': ['not-a-string']},
            {'refresh': 'malformed.jwt.token'},
            {'refresh': str(expired_refresh)},
            {'refresh': access},
        ]
        for payload in invalid_payloads:
            res = self.client.post('/api/logout/', payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertNotIn(access, str(res.data))

    def test_user_a_cannot_blacklist_user_b_refresh_token(self):
        access_a, _ = self._login('logout_user_a')
        _, refresh_b = self._login('logout_user_b')

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_a}')
        res = self.client.post('/api/logout/', {'refresh': refresh_b}, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.assertNotIn(refresh_b, str(res.data))

        self.client.credentials()
        refresh_res = self.client.post('/api/token/refresh/', {'refresh': refresh_b}, format='json')
        self.assertEqual(refresh_res.status_code, status.HTTP_200_OK)

    def test_password_change_revokes_existing_access_and_refresh_tokens(self):
        old_access, old_refresh = self._login('logout_user_a')

        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {old_access}')
        self.assertEqual(self.client.get('/api/profile/').status_code, status.HTTP_200_OK)

        self.user_a.set_password('BrandNewPassword123!')
        self.user_a.save()

        # Previously issued access and refresh tokens must be rejected
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {old_access}')
        self.assertEqual(self.client.get('/api/profile/').status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials()
        refresh_res = self.client.post('/api/token/refresh/', {'refresh': old_refresh}, format='json')
        self.assertEqual(refresh_res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Fresh login with updated password issues valid tokens
        new_access, new_refresh = self._login('logout_user_a', password='BrandNewPassword123!')
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {new_access}')
        self.assertEqual(self.client.get('/api/profile/').status_code, status.HTTP_200_OK)
        self.client.credentials()
        new_refresh_res = self.client.post('/api/token/refresh/', {'refresh': new_refresh}, format='json')
        self.assertEqual(new_refresh_res.status_code, status.HTTP_200_OK)


class ProfileTests(APITestCase):
    def setUp(self):
        self.family_a = Family.objects.create(name='Alpha Family')
        self.family_b = Family.objects.create(name='Beta Family')

        self.no_family_user = User.objects.create_user(
            username='solo_user',
            first_name='Solo',
            last_name='Member',
            email='solo@example.com',
            password='StrongPassword123!',
            family=None,
            family_role='son',
            is_family_admin=False,
        )
        self.admin_a = User.objects.create_user(
            username='alpha_admin',
            first_name='Alpha',
            last_name='Admin',
            email='alpha_admin@example.com',
            password='StrongPassword123!',
            family=self.family_a,
            family_role='father',
            is_family_admin=True,
        )
        self.member_a = User.objects.create_user(
            username='alpha_member',
            first_name='Alpha',
            last_name='Daughter',
            email='alpha_daughter@example.com',
            password='StrongPassword123!',
            family=self.family_a,
            family_role='daughter',
            is_family_admin=False,
        )
        self.admin_b = User.objects.create_user(
            username='beta_admin',
            email='beta_admin@example.com',
            password='StrongPassword123!',
            family=self.family_b,
            family_role='mother',
            is_family_admin=True,
        )

    def _authenticate_with_jwt(self, user):
        token = str(AccessToken.for_user(user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_unauthenticated_get_patch_and_put_rejected(self):
        self.client.credentials()
        self.assertEqual(self.client.get('/api/profile/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            self.client.patch('/api/profile/', {'first_name': 'Blocked'}, format='json').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.put('/api/profile/', {'first_name': 'Blocked'}, format='json').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_authenticated_put_returns_405_and_post_delete_unsupported(self):
        self._authenticate_with_jwt(self.member_a)
        put_res = self.client.put(
            '/api/profile/',
            {'first_name': 'Replace', 'email': 'replace@example.com'},
            format='json',
        )
        self.assertEqual(put_res.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(
            self.client.post('/api/profile/', {'first_name': 'Post'}, format='json').status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.assertEqual(
            self.client.delete('/api/profile/').status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )
        self.member_a.refresh_from_db()
        self.assertEqual(self.member_a.first_name, 'Alpha')

    def test_profile_for_user_without_family(self):
        self._authenticate_with_jwt(self.no_family_user)
        res = self.client.get('/api/profile/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['message'], 'Welcome to HomeMemory!')
        self.assertEqual(res.data['id'], self.no_family_user.id)
        self.assertEqual(res.data['username'], 'solo_user')
        self.assertEqual(res.data['family_role'], 'son')
        self.assertIsNone(res.data['family'])
        self.assertIsNone(res.data['family_name'])
        self.assertFalse(res.data['is_family_admin'])

    def test_profile_for_family_admin_and_regular_member(self):
        self._authenticate_with_jwt(self.admin_a)
        admin_res = self.client.get('/api/profile/')
        self.assertEqual(admin_res.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_res.data['message'], 'Welcome to HomeMemory!')
        self.assertEqual(admin_res.data['family'], self.family_a.id)
        self.assertEqual(admin_res.data['family_name'], 'Alpha Family')
        self.assertTrue(admin_res.data['is_family_admin'])

        self._authenticate_with_jwt(self.member_a)
        member_res = self.client.get('/api/profile/')
        self.assertEqual(member_res.status_code, status.HTTP_200_OK)
        self.assertEqual(member_res.data['id'], self.member_a.id)
        self.assertEqual(member_res.data['family'], self.family_a.id)
        self.assertEqual(member_res.data['family_name'], 'Alpha Family')
        self.assertFalse(member_res.data['is_family_admin'])
        self.assertNotEqual(member_res.data['username'], 'beta_admin')

    def test_patch_single_multi_and_empty_updates(self):
        self._authenticate_with_jwt(self.member_a)

        single_res = self.client.patch(
            '/api/profile/',
            {'phone': '+91 91234-56789'},
            format='json',
        )
        self.assertEqual(single_res.status_code, status.HTTP_200_OK)
        self.assertEqual(single_res.data['message'], 'Profile updated successfully.')
        self.assertEqual(single_res.data['phone'], '+91 91234-56789')
        self.assertEqual(single_res.data['family'], self.family_a.id)
        self.assertEqual(single_res.data['family_name'], 'Alpha Family')

        multi_res = self.client.patch(
            '/api/profile/',
            {
                'first_name': 'Ananya',
                'last_name': 'Sharma',
                'email': 'ananya.updated@example.com',
                'phone': '9123456789',
            },
            format='json',
        )
        self.assertEqual(multi_res.status_code, status.HTTP_200_OK)
        self.assertEqual(multi_res.data['message'], 'Profile updated successfully.')
        self.assertEqual(multi_res.data['first_name'], 'Ananya')
        self.assertEqual(multi_res.data['last_name'], 'Sharma')
        self.assertEqual(multi_res.data['email'], 'ananya.updated@example.com')
        self.assertEqual(multi_res.data['phone'], '9123456789')

        empty_res = self.client.patch('/api/profile/', {}, format='json')
        self.assertEqual(empty_res.status_code, status.HTTP_200_OK)

        self.member_a.refresh_from_db()
        self.assertEqual(self.member_a.first_name, 'Ananya')
        self.assertEqual(self.member_a.last_name, 'Sharma')
        self.assertEqual(self.member_a.email, 'ananya.updated@example.com')
        self.assertEqual(self.member_a.phone, '9123456789')

    def test_patch_rejects_invalid_email_null_length_and_non_string_types(self):
        self._authenticate_with_jwt(self.member_a)

        bad_email_res = self.client.patch(
            '/api/profile/',
            {'email': 'not-an-email'},
            format='json',
        )
        self.assertEqual(bad_email_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', bad_email_res.data)

        for field in ['first_name', 'last_name', 'email', 'phone']:
            null_res = self.client.patch('/api/profile/', {field: None}, format='json')
            self.assertEqual(null_res.status_code, status.HTTP_400_BAD_REQUEST)

        long_phone_res = self.client.patch(
            '/api/profile/',
            {'phone': '1234567890123456'},
            format='json',
        )
        self.assertEqual(long_phone_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('phone', long_phone_res.data)

        long_first_res = self.client.patch(
            '/api/profile/',
            {'first_name': 'A' * 151},
            format='json',
        )
        self.assertEqual(long_first_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('first_name', long_first_res.data)

        long_last_res = self.client.patch(
            '/api/profile/',
            {'last_name': 'B' * 151},
            format='json',
        )
        self.assertEqual(long_last_res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('last_name', long_last_res.data)

        bad_type_payloads = [
            {'first_name': ['bad']},
            {'last_name': {'nested': 'bad'}},
            {'phone': 9876543210},
            {'email': True},
        ]
        for payload in bad_type_payloads:
            type_res = self.client.patch('/api/profile/', payload, format='json')
            self.assertEqual(type_res.status_code, status.HTTP_400_BAD_REQUEST)

        self.member_a.refresh_from_db()
        self.assertEqual(self.member_a.first_name, 'Alpha')
        self.assertEqual(self.member_a.last_name, 'Daughter')
        self.assertEqual(self.member_a.email, 'alpha_daughter@example.com')
        self.assertEqual(self.member_a.phone, '')

    def test_patch_rejects_protected_fields_individually_and_atomically_when_mixed(self):
        self._authenticate_with_jwt(self.member_a)

        protected_payloads = [
            {'id': 9999},
            {'username': 'hijacked_username'},
            {'family': self.family_b.id},
            {'family_name': 'Beta Family'},
            {'family_role': 'father'},
            {'is_family_admin': True},
            {'is_staff': True},
            {'is_superuser': True},
            {'password': 'NewPassword123!'},
        ]
        for payload in protected_payloads:
            res = self.client.patch('/api/profile/', payload, format='json')
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

        mixed_res = self.client.patch(
            '/api/profile/',
            {
                'first_name': 'ShouldNotSave',
                'is_family_admin': True,
                'family': self.family_b.id,
            },
            format='json',
        )
        self.assertEqual(mixed_res.status_code, status.HTTP_400_BAD_REQUEST)

        self.member_a.refresh_from_db()
        self.assertEqual(self.member_a.first_name, 'Alpha')
        self.assertEqual(self.member_a.username, 'alpha_member')
        self.assertEqual(self.member_a.family_id, self.family_a.id)
        self.assertEqual(self.member_a.family_role, 'daughter')
        self.assertFalse(self.member_a.is_family_admin)
        self.assertFalse(self.member_a.is_staff)
        self.assertFalse(self.member_a.is_superuser)


class FamilyBoundaryTests(APITestCase):
    def setUp(self):
        self.family_a = Family.objects.create(name='Family One')
        self.family_b = Family.objects.create(name='Family Two')

        self.no_family_user = User.objects.create_user(
            username='unassigned_user',
            email='unassigned@example.com',
            password='StrongPassword123!',
            family=None,
            family_role='father',
            is_family_admin=False,
        )
        self.member_a = User.objects.create_user(
            username='member_one',
            email='member_one@example.com',
            password='StrongPassword123!',
            family=self.family_a,
            family_role='son',
            is_family_admin=False,
        )
        self.admin_a = User.objects.create_user(
            username='admin_one',
            email='admin_one@example.com',
            password='StrongPassword123!',
            family=self.family_a,
            family_role='father',
            is_family_admin=True,
        )
        self.admin_b = User.objects.create_user(
            username='admin_two',
            email='admin_two@example.com',
            password='StrongPassword123!',
            family=self.family_b,
            family_role='mother',
            is_family_admin=True,
        )

    def _authenticate_with_jwt(self, user):
        token = str(AccessToken.for_user(user))
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')

    def test_unauthenticated_family_endpoints_return_401(self):
        self.client.credentials()
        self.assertEqual(self.client.get('/api/families/').status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            self.client.post('/api/families/', {'name': 'No Auth Family'}, format='json').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get('/api/families/members/').status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_no_family_user_receives_empty_family_and_member_lists(self):
        self._authenticate_with_jwt(self.no_family_user)
        fam_res = self.client.get('/api/families/')
        mem_res = self.client.get('/api/families/members/')
        self.assertEqual(fam_res.status_code, status.HTTP_200_OK)
        self.assertEqual(mem_res.status_code, status.HTTP_200_OK)
        self.assertEqual(fam_res.data, [])
        self.assertEqual(mem_res.data, [])

    def test_no_family_user_creates_family_and_becomes_admin(self):
        self._authenticate_with_jwt(self.no_family_user)
        create_res = self.client.post(
            '/api/families/',
            {'name': 'Created Workspace'},
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        created_family_id = create_res.data['id']

        self.no_family_user.refresh_from_db()
        self.assertEqual(self.no_family_user.family_id, created_family_id)
        self.assertTrue(self.no_family_user.is_family_admin)

        profile_res = self.client.get('/api/profile/')
        self.assertEqual(profile_res.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_res.data['family'], created_family_id)
        self.assertEqual(profile_res.data['family_name'], 'Created Workspace')
        self.assertTrue(profile_res.data['is_family_admin'])

        fam_res = self.client.get('/api/families/')
        mem_res = self.client.get('/api/families/members/')
        self.assertEqual([item['id'] for item in fam_res.data], [created_family_id])
        self.assertEqual([item['id'] for item in mem_res.data], [self.no_family_user.id])

    def test_existing_family_member_cannot_create_another_family(self):
        self._authenticate_with_jwt(self.member_a)
        res = self.client.post(
            '/api/families/',
            {'name': 'Second Family'},
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
        self.member_a.refresh_from_db()
        self.assertEqual(self.member_a.family_id, self.family_a.id)
        self.assertFalse(self.member_a.is_family_admin)

    def test_cross_family_isolation_on_family_and_member_lists(self):
        self._authenticate_with_jwt(self.member_a)
        fam_res = self.client.get('/api/families/')
        mem_res = self.client.get('/api/families/members/')
        self.assertEqual(fam_res.status_code, status.HTTP_200_OK)
        self.assertEqual(mem_res.status_code, status.HTTP_200_OK)

        fam_ids = [item['id'] for item in fam_res.data]
        mem_usernames = {item['username'] for item in mem_res.data}
        self.assertEqual(fam_ids, [self.family_a.id])
        self.assertEqual(mem_usernames, {'member_one', 'admin_one'})
        self.assertNotIn('admin_two', mem_usernames)
        self.assertNotIn('unassigned_user', mem_usernames)

        self._authenticate_with_jwt(self.admin_b)
        b_fam_res = self.client.get('/api/families/')
        b_mem_res = self.client.get('/api/families/members/')
        self.assertEqual([item['id'] for item in b_fam_res.data], [self.family_b.id])
        self.assertEqual({item['username'] for item in b_mem_res.data}, {'admin_two'})
