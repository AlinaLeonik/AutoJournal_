from django.contrib.auth.models import User
from rest_framework.test import APITestCase


class AuthTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')

    def get_tokens(self):
        resp = self.client.post(
            '/api/auth/login/', {'username': 'alina', 'password': 'pass12345'}
        )
        return resp.data

    def test_register_creates_user_with_hashed_password(self):
        resp = self.client.post(
            '/api/auth/register/',
            {'username': 'new', 'email': 'n@mail.ru', 'password': 'strongpass1'},
        )
        self.assertEqual(resp.status_code, 201)
        self.assertNotIn('password', resp.data)
        user = User.objects.get(username='new')
        self.assertNotEqual(user.password, 'strongpass1')
        self.assertTrue(user.check_password('strongpass1'))

    def test_register_short_password_rejected(self):
        resp = self.client.post(
            '/api/auth/register/', {'username': 'x', 'password': '123'}
        )
        self.assertEqual(resp.status_code, 400)

    def test_login_returns_tokens(self):
        tokens = self.get_tokens()
        self.assertIn('access', tokens)
        self.assertIn('refresh', tokens)

    def test_login_wrong_password(self):
        resp = self.client.post(
            '/api/auth/login/', {'username': 'alina', 'password': 'wrong'}
        )
        self.assertEqual(resp.status_code, 401)

    def test_refresh_gives_new_access(self):
        tokens = self.get_tokens()
        resp = self.client.post(
            '/api/auth/token/refresh/', {'refresh': tokens['refresh']}
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('access', resp.data)

    def test_logout_blacklists_refresh_token(self):
        tokens = self.get_tokens()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        resp = self.client.post('/api/auth/logout/', {'refresh': tokens['refresh']})
        self.assertEqual(resp.status_code, 205)
        self.client.credentials()
        resp = self.client.post(
            '/api/auth/token/refresh/', {'refresh': tokens['refresh']}
        )
        self.assertEqual(resp.status_code, 401)

    def test_protected_url_requires_token(self):
        self.assertEqual(self.client.get('/api/car/').status_code, 401)
        tokens = self.get_tokens()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        # машины у пользователя нет, значит 404: доступ есть, но данных нет
        self.assertEqual(self.client.get('/api/car/').status_code, 404)

    def test_me_returns_username(self):
        tokens = self.get_tokens()
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        resp = self.client.get('/api/auth/me/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['username'], 'alina')
        self.client.credentials()
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)