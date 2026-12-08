from datetime import date
from io import BytesIO

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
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

class ExportCSVTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('csv_user', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    def test_export_csv_format(self):
        """Проверяем, что файл создается с нужными заголовками и данными"""
        Refueling.objects.create(car=self.car, liters=10, cost=500, mileage=1000, date='2026-11-01')
        
        resp = self.client.get('/api/export/csv/')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('attachment; filename="autojournal_export.csv"', resp['Content-Disposition'])
        
        # Читаем CSV из ответа (utf-8-sig нужен для правильного чтения)
        content = resp.content.decode('utf-8-sig')
        lines = content.strip().replace('\r\n', '\n').split('\n')
        
        # Проверяем заголовки
        self.assertEqual(lines[0], 'date;type;sum;km;liters;note')
        # Проверяем, что запись попала в файл
        self.assertIn('01.11.2026;fuel;500.00;1000;10.00;', lines[1])

    def test_export_csv_protects_against_excel_formulas(self):
        """Проверяем, что опасные символы экранируются"""
        # Создаем запись с описанием, начинающимся на =
        Expense.objects.create(
            car=self.car, category='other', cost=100, 
            description='=SUM(A1:A10)', date='2026-11-01'
        )
        
        resp = self.client.get('/api/export/csv/')
        content = resp.content.decode('utf-8-sig')
        
        # В файле должно быть '=SUM..., а не =SUM...
        self.assertIn("'=SUM(A1:A10)", content)

class ImportCSVTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('import_user', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    def test_import_csv_success(self):
        """Проверяем, что правильный CSV загружается"""
        csv_content = (
            "date;type;sum;km;liters;note\n"
            "01.11.2026;fuel;500.00;1000;10.00;АИ-95\n"
            "05.11.2026;service;300.00;2000;;Замена масла\n"
            "10.11.2026;ins;200.00;;;Страховка\n"
        )
        file = SimpleUploadedFile("test.csv", csv_content.encode('utf-8'), content_type="text/csv")
        
        resp = self.client.post('/api/import/csv/', {'file': file}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['imported'], 3)
        self.assertEqual(len(resp.data['errors']), 0)

        self.assertEqual(Refueling.objects.count(), 1)
        self.assertEqual(ServiceRecord.objects.count(), 1)
        self.assertEqual(Expense.objects.count(), 1)
        
        expense = Expense.objects.first()
        self.assertEqual(expense.category, 'ins')

    def test_import_csv_handles_errors(self):
        """Проверяем, что битые строки пропускаются, а хорошие загружаются"""
        csv_content = (
            "date;type;sum;km;liters;note\n"
            "01.11.2026;fuel;500.00;1000;10.00;Хорошая строка\n"
            "битая_дата;fuel;500;1000;10;Плохая строка\n"
        )
        file = SimpleUploadedFile("test.csv", csv_content.encode('utf-8'), content_type="text/csv")
        
        resp = self.client.post('/api/import/csv/', {'file': file}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['imported'], 1)
        self.assertEqual(len(resp.data['errors']), 1) # Одна ошибка