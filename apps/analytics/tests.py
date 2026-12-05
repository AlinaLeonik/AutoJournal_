from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase
from datetime import date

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


class AnalyticsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)

    def add_fuel(self, day, cost):
        Refueling.objects.create(car=self.car, date=day, cost=cost)

    def add_service(self, day, cost):
        ServiceRecord.objects.create(
            car=self.car, date=day, work_type='Работа', mileage=1, cost=cost
        )

    def test_requires_authentication(self):
        self.assertEqual(self.client.get('/api/analytics/').status_code, 401)

    def test_month_and_year_totals(self):
        self.add_fuel(date(2026, 11, 10), 100)
        self.add_fuel(date(2026, 11, 20), 50)
        self.add_service(date(2026, 11, 15), 150)
        self.add_fuel(date(2026, 5, 5), 200)       # другой месяц того же года
        self.add_service(date(2025, 11, 15), 1000)  # другой год

        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/analytics/?year=2026&month=11')
        self.assertEqual(resp.status_code, 200)

        month = resp.data['month']
        self.assertEqual(month['total'], 300)
        self.assertEqual([c['sum'] for c in month['categories']], [150, 150])
        self.assertEqual([c['percent'] for c in month['categories']], [50.0, 50.0])

        year = resp.data['year']
        self.assertEqual(year['total'], 500)
        self.assertEqual([c['percent'] for c in year['categories']], [70.0, 30.0])

    def test_empty_period_has_zero_percent(self):
        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/analytics/?year=2026&month=1')
        self.assertEqual(resp.data['month']['total'], 0)
        self.assertEqual([c['percent'] for c in resp.data['month']['categories']], [0, 0])

    def test_refueling_without_cost_is_ignored(self):
        Refueling.objects.create(car=self.car, date=date(2026, 11, 10), liters=30)
        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/analytics/?year=2026&month=11')
        self.assertEqual(resp.data['month']['total'], 0)

    def test_default_period_is_current_month(self):
        self.add_fuel(timezone.localdate(), 70)
        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/analytics/')
        self.assertEqual(resp.data['month']['total'], 70)

    def test_invalid_params_return_400(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get('/api/analytics/?month=13').status_code, 400)
        self.assertEqual(self.client.get('/api/analytics/?year=abc').status_code, 400)

    def test_other_users_data_not_counted(self):
        other = User.objects.create_user('other', password='pass12345')
        other_car = Car.objects.create(owner=other, brand='Audi', model='A4', year=2015)
        Refueling.objects.create(car=other_car, date=date(2026, 11, 10), cost=999)
        self.add_fuel(date(2026, 11, 10), 10)

        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/analytics/?year=2026&month=11')
        self.assertEqual(resp.data['month']['total'], 10)