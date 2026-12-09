from decimal import Decimal
from datetime import date

from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.fuel.models import Refueling
from apps.service.models import ServiceRecord
from apps.expenses.models import Expense
from .models import Car
from .services import get_avg_consumption, get_current_mileage, get_year_total


class CarApiTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        self.other = User.objects.create_user('other', password='pass12345')

    def test_requires_authentication(self):
        for url in ('/api/car/', '/api/car/create/', '/api/car/header/'):
            self.assertEqual(self.client.get(url).status_code, 401)

    def test_create_car_sets_owner_automatically(self):
        self.client.force_authenticate(self.user)
        resp = self.client.post(
            '/api/car/create/', {'brand': 'BMW', 'model': 'e36', 'year': 1996}
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(Car.objects.get().owner, self.user)

    def test_cannot_create_second_car(self):
        Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)
        resp = self.client.post(
            '/api/car/create/', {'brand': 'Audi', 'model': 'A4', 'year': 2015}
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(Car.objects.count(), 1)

    def test_user_sees_only_own_car(self):
        Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        Car.objects.create(owner=self.other, brand='Audi', model='A4', year=2015)
        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/car/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['brand'], 'BMW')

    def test_no_car_returns_404(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get('/api/car/').status_code, 404)
        self.assertEqual(self.client.get('/api/car/header/').status_code, 404)

    def test_header_has_mileage_and_consumption(self):
        car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        for mileage, liters in ((100000, 40), (100500, 35), (101000, 38)):
            Refueling.objects.create(car=car, mileage=mileage, liters=liters)
        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/car/header/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['mileage'], 101000)
        self.assertEqual(resp.data['avg_consumption'], Decimal('7.30'))


class ServicesTests(APITestCase):
    def setUp(self):
        user = User.objects.create_user('alina', password='pass12345')
        self.car = Car.objects.create(
            owner=user, brand='BMW', model='e36', year=1996, start_mileage=50000
        )

    def test_mileage_without_records_is_start_mileage(self):
        self.assertEqual(get_current_mileage(self.car), 50000)

    def test_mileage_is_max_of_all_records(self):
        Refueling.objects.create(car=self.car, mileage=100000, liters=40)
        ServiceRecord.objects.create(
            car=self.car, work_type='Масло', mileage=101200, cost=100
        )
        self.assertEqual(get_current_mileage(self.car), 101200)

    def test_consumption_needs_two_refuelings(self):
        self.assertIsNone(get_avg_consumption(self.car))
        Refueling.objects.create(car=self.car, mileage=100000, liters=40)
        self.assertIsNone(get_avg_consumption(self.car))

    def test_consumption_value(self):
        for mileage, liters in ((100000, 40), (100500, 35), (101000, 38)):
            Refueling.objects.create(car=self.car, mileage=mileage, liters=liters)
        self.assertEqual(get_avg_consumption(self.car), Decimal('7.30'))

    def test_refuelings_without_mileage_are_ignored(self):
        Refueling.objects.create(car=self.car, mileage=100000, liters=40)
        Refueling.objects.create(car=self.car, liters=35)
        self.assertIsNone(get_avg_consumption(self.car))


class MileageAndYearTotalTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        self.car = Car.objects.create(
            owner=self.user, brand='BMW', model='e36', year=1996, start_mileage=50000
        )

    def test_mileage_includes_expenses(self):
        Expense.objects.create(
            car=self.car, category='ins', date=date(2026, 5, 1), cost=10, mileage=120000
        )
        self.assertEqual(get_current_mileage(self.car), 120000)

    def test_year_total_sums_all_tables_for_year(self):
        year = timezone.localdate().year
        Refueling.objects.create(car=self.car, date=date(year, 3, 1), cost=100)
        ServiceRecord.objects.create(
            car=self.car, date=date(year, 4, 1), work_type='Масло', mileage=1, cost=50
        )
        Expense.objects.create(car=self.car, category='ins', date=date(year, 5, 1), cost=30)
        Expense.objects.create(car=self.car, category='tax', date=date(year - 1, 5, 1), cost=999)
        self.assertEqual(get_year_total(self.car, year), Decimal('180'))

    def test_year_total_is_zero_without_records(self):
        self.assertEqual(get_year_total(self.car, 2026), Decimal('0'))

    def test_header_has_year_total(self):
        year = timezone.localdate().year
        Refueling.objects.create(car=self.car, date=date(year, 3, 1), cost=100)
        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/car/header/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Decimal(resp.data['year_total']), Decimal('100'))