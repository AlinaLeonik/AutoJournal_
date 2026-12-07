from datetime import date
from io import BytesIO

from django.contrib.auth.models import User
from openpyxl import load_workbook
from rest_framework.test import APITestCase

from apps.cars.models import Car
from apps.fuel.models import Refueling
from apps.expenses.models import Expense
from apps.service.models import ServiceRecord

HEADER = ('Дата', 'Тип', 'Описание', 'Литры', 'Пробег, км', 'Сумма')


class ReportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)

    def download(self, query=''):
        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/reports/' + query)
        if resp.status_code != 200:
            return resp, None
        workbook = load_workbook(BytesIO(resp.content))
        return resp, list(workbook.active.values)

    def test_requires_authentication(self):
        self.assertEqual(self.client.get('/api/reports/').status_code, 401)

    def test_no_car_returns_404(self):
        other = User.objects.create_user('nocar', password='pass12345')
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get('/api/reports/').status_code, 404)

    def test_file_headers(self):
        resp, _ = self.download()
        self.assertEqual(resp.status_code, 200)
        self.assertIn('spreadsheetml', resp['Content-Type'])
        self.assertTrue(resp['Content-Disposition'].startswith('attachment'))

    def test_rows_sorted_by_date_with_total(self):
        Refueling.objects.create(car=self.car, date=date(2026, 11, 10), fuel_type='AI95',
                                 liters=40, cost=100, mileage=100000)
        ServiceRecord.objects.create(car=self.car, date=date(2026, 11, 5),
                                     work_type='Масло', mileage=99000, cost=50)
        Refueling.objects.create(car=self.car, date=date(2026, 11, 20), cost=30)

        _, rows = self.download()

        self.assertEqual(rows[0], HEADER)
        self.assertEqual(len(rows), 5)  # шапка, три операции, итог

        self.assertEqual(rows[1][0], '05.11.2026')
        self.assertEqual(rows[1][1:3], ('ТО', 'Масло'))
        self.assertEqual(rows[2][0], '10.11.2026')
        self.assertEqual(rows[2][1:3], ('Заправка', 'АИ-95'))
        self.assertEqual(rows[3][0], '20.11.2026')

        self.assertEqual(rows[4], (None, None, None, None, 'Итого:', 180))

    def test_period_filter(self):
        for day in (date(2026, 10, 1), date(2026, 11, 10), date(2026, 12, 25)):
            Refueling.objects.create(car=self.car, date=day, cost=10)

        _, rows = self.download('?date_from=2026-11-01&date_to=2026-11-30')
        self.assertEqual(len(rows), 3)  # шапка, одна операция, итог
        self.assertEqual(rows[1][0], '10.11.2026') 

    def test_empty_report_has_zero_total(self):
        _, rows = self.download()
        self.assertEqual(rows[0], HEADER)
        self.assertEqual(rows[-1], (None, None, None, None, 'Итого:', 0))

    def test_invalid_dates_return_400(self):
        self.client.force_authenticate(self.user)
        for query in ('?date_from=abc', '?date_to=2026-02-30',
                      '?date_from=2026-12-01&date_to=2026-01-01'):
            self.assertEqual(self.client.get('/api/reports/' + query).status_code, 400)

    def test_other_users_data_not_included(self):
        other = User.objects.create_user('other', password='pass12345')
        other_car = Car.objects.create(owner=other, brand='Audi', model='A4', year=2015)
        Refueling.objects.create(car=other_car, date=date(2026, 11, 10), cost=999)
        Refueling.objects.create(car=self.car, date=date(2026, 11, 10), cost=10)

        _, rows = self.download()
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[-1][5], 10)

class SaleReportTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('report_user', password='pass12345')
        self.car = Car.objects.create(
            owner=self.user, 
            brand='BMW', model='e36', year=1996, 
            plate='A123AA', vin='1234567890'
        )
        self.client.force_authenticate(self.user)

    def test_sale_report_default_categories(self):
        """По умолчанию заправки скрыты, а ТО и страховки включены"""
        Refueling.objects.create(car=self.car, liters=10, cost=500)
        ServiceRecord.objects.create(car=self.car, work_type='ТО', mileage=1000, cost=1000)
        Expense.objects.create(car=self.car, category='ins', cost=300)

        resp = self.client.get('/api/reports/sale/')
        self.assertEqual(resp.status_code, 200)
        
        # Должно быть 2 записи (ТО и страховка), заправка скрыта
        self.assertEqual(resp.data['stats']['records_count'], 2)
        self.assertEqual(resp.data['stats']['total_sum'], 1300.0)
        self.assertEqual(resp.data['car']['plate'], 'A123AA')

    def test_sale_report_filter_categories(self):
        """Проверяем, что можно запросить только определенные категории"""
        ServiceRecord.objects.create(car=self.car, work_type='ТО', mileage=1000, cost=1000)
        Expense.objects.create(car=self.car, category='ins', cost=300)
        Expense.objects.create(car=self.car, category='tax', cost=200)

        # Запрашиваем только налог (tax)
        resp = self.client.get('/api/reports/sale/?categories=tax')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['stats']['records_count'], 1)
        self.assertEqual(resp.data['stats']['total_sum'], 200.0)

    def test_sale_report_invalid_category(self):
        """Неверная категория возвращает 400"""
        resp = self.client.get('/api/reports/sale/?categories=invalid_cat')
        self.assertEqual(resp.status_code, 400)