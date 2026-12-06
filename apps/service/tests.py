from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase
from datetime import date

from apps.cars.models import Car
from .models import ServiceRecord


class ServiceRecordTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    def test_requires_authentication(self):
        # Без токена доступа быть не должно
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get('/api/service-records/').status_code, 401)

    def test_date_defaults_to_today(self):
        # Если дату не передали, подставляется сегодняшняя
        data = {
            'work_type': 'Замена масла',
            'mileage': 150000,
            'cost': '5000.00'
        }
        resp = self.client.post('/api/service-records/', data)
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['date'], str(timezone.localdate()))

    def test_create_service_record(self):
        # Успешное создание записи ТО
        data = {
            'date': '2026-11-15',
            'work_type': 'Замена тормозных колодок',
            'mileage': 100000,
            'cost': '300.00',
            'comment': 'Передние колодки'
        }
        resp = self.client.post('/api/service-records/', data)
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['work_type'], 'Замена тормозных колодок')
        self.assertEqual(resp.data['mileage'], 100000)

    def test_other_users_records_not_included(self):
        # Пользователь не должен видеть чужие записи ТО
        other = User.objects.create_user('other', password='pass12345')
        other_car = Car.objects.create(owner=other, brand='Audi', model='A4', year=2015)
        ServiceRecord.objects.create(car=other_car, work_type='Чужая работа', mileage=1, cost=1)
        
        # Создаем свою запись
        ServiceRecord.objects.create(car=self.car, work_type='Своя работа', mileage=2, cost=2)

        resp = self.client.get('/api/service-records/')
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['work_type'], 'Своя работа')