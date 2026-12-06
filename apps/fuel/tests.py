from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase
from datetime import date

from apps.cars.models import Car
from .models import Refueling


class RefuelingTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    def test_requires_authentication(self):
        # Без токена доступа быть не должно
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get('/api/refuelings/').status_code, 401)

    def test_requires_liters_or_cost(self):
        # Если не передать ни литры, ни сумму, должна быть ошибка 400
        resp = self.client.post('/api/refuelings/', {'fuel_type': 'AI95'})
        self.assertEqual(resp.status_code, 400)
        self.assertIn('Укажите литры или сумму', str(resp.data))

    def test_date_defaults_to_today(self):
        # Если дату не передали, должна подставиться сегодняшняя
        resp = self.client.post('/api/refuelings/', {'liters': '30.00'})
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['date'], str(timezone.localdate()))

    def test_accepts_only_cost(self):
        # Можно передать только сумму (без литров)
        resp = self.client.post('/api/refuelings/', {'cost': '2500.00'})
        self.assertEqual(resp.status_code, 201)
        self.assertIsNone(resp.data['liters'])
        self.assertEqual(resp.data['cost'], '2500.00')

    def test_price_per_liter_calculation(self):
        # Если есть и литры, и сумма, должна считаться цена за литр
        resp = self.client.post('/api/refuelings/', {'liters': '10.00', 'cost': '500.00'})
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['price_per_liter'], 50.0)

    def test_other_users_records_not_included(self):
        # Пользователь не должен видеть чужие заправки
        other = User.objects.create_user('other', password='pass12345')
        other_car = Car.objects.create(owner=other, brand='Audi', model='A4', year=2015)
        Refueling.objects.create(car=other_car, liters=99)
        
        # Создаем свою заправку
        Refueling.objects.create(car=self.car, liters=10)

        resp = self.client.get('/api/refuelings/')
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['liters'], '10.00')