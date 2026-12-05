from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from apps.cars.models import Car
from apps.fuel.models import Refueling
from apps.service.models import ServiceRecord


class OverviewTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)

    def test_requires_authentication(self):
        self.assertEqual(self.client.get('/api/overview/').status_code, 401)

    def test_no_car_returns_404(self):
        other = User.objects.create_user('nocar', password='pass12345')
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get('/api/overview/').status_code, 404)

    def test_returns_last_five_from_both_tables_newest_first(self):
        # порядок добавления: F1, S1, F2, S2, F3, S3, F4
        Refueling.objects.create(car=self.car, liters=10)
        ServiceRecord.objects.create(car=self.car, work_type='S1', mileage=1, cost=1)
        Refueling.objects.create(car=self.car, liters=20)
        ServiceRecord.objects.create(car=self.car, work_type='S2', mileage=2, cost=2)
        Refueling.objects.create(car=self.car, liters=30)
        ServiceRecord.objects.create(car=self.car, work_type='S3', mileage=3, cost=3)
        Refueling.objects.create(car=self.car, liters=40)

        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/overview/')

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 5)
        # новые первыми: F4, S3, F3, S2, F2
        self.assertEqual(
            [item['type'] for item in resp.data],
            ['fuel', 'service', 'fuel', 'service', 'fuel'],
        )
        self.assertEqual(resp.data[0]['liters'], 40)
        self.assertEqual(resp.data[1]['title'], 'S3')

    def test_other_users_records_not_included(self):
        other = User.objects.create_user('other', password='pass12345')
        other_car = Car.objects.create(owner=other, brand='Audi', model='A4', year=2015)
        Refueling.objects.create(car=other_car, liters=99)
        Refueling.objects.create(car=self.car, liters=10)

        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/overview/')
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['liters'], 10)