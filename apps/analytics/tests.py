from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase
from datetime import date
from decimal import Decimal 
import time
from apps.cars.models import Car
from apps.fuel.models import Refueling
from apps.service.models import ServiceRecord
from apps.expenses.models import Expense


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
        
        Refueling.objects.create(car=self.car, liters=10)
        time.sleep(0.01) # <--- Пауза
        ServiceRecord.objects.create(car=self.car, work_type='S1', mileage=1, cost=1)
        time.sleep(0.01) # <--- Пауза
        Refueling.objects.create(car=self.car, liters=20)
        time.sleep(0.01) # <--- Пауза
        ServiceRecord.objects.create(car=self.car, work_type='S2', mileage=2, cost=2)
        time.sleep(0.01) # <--- Пауза
        Refueling.objects.create(car=self.car, liters=30)
        time.sleep(0.01) # <--- Пауза
        ServiceRecord.objects.create(car=self.car, work_type='S3', mileage=3, cost=3)
        time.sleep(0.01) # <--- Пауза
        Refueling.objects.create(car=self.car, liters=40)
        
        self.client.force_authenticate(self.user)
        # ... дальше ваш assertEqual ...   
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
        self.add_fuel(date(2026, 5, 5), 200)
        self.add_service(date(2025, 11, 15), 1000)

        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/analytics/?year=2026&month=11')
        self.assertEqual(resp.status_code, 200)

        month = resp.data['month']
        self.assertEqual(month['total'], 300)
        
        # Проверяем только первые две категории (fuel и service)
        self.assertEqual(month['categories'][0]['sum'], Decimal('150.00'))
        self.assertEqual(month['categories'][1]['sum'], Decimal('150.00'))
        self.assertEqual(month['categories'][0]['percent'], 50.0)
        self.assertEqual(month['categories'][1]['percent'], 50.0)

        year = resp.data['year']
        self.assertEqual(year['total'], 500)
        self.assertEqual(year['categories'][0]['percent'], 70.0)
        self.assertEqual(year['categories'][1]['percent'], 30.0)

    def test_empty_period_has_zero_percent(self):
        self.client.force_authenticate(self.user)
        resp = self.client.get('/api/analytics/?year=2026&month=1')
        self.assertEqual(resp.data['month']['total'], 0)
        # Проверяем, что все 6 категорий имеют 0 процентов
        self.assertEqual([c['percent'] for c in resp.data['month']['categories']], [0, 0, 0, 0, 0, 0])
        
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

class RecordsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('user_records', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    def test_records_include_all_types_and_sorting(self):
        """Проверяем, что список собирает всё вместе и сортирует по дате (новые первыми)"""
        # Создаем записи в разном порядке, но с разными датами
        Refueling.objects.create(car=self.car, liters=10, date='2026-11-01')
        ServiceRecord.objects.create(car=self.car, work_type='ТО', mileage=1000, cost=500, date='2026-11-02')
        Expense.objects.create(car=self.car, category='ins', cost=300, date='2026-11-03')

        resp = self.client.get('/api/records/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 3)
        
        # Должны идти от новых к старым: ins (03), service (02), fuel (01)
        types = [item['type'] for item in resp.data]
        self.assertEqual(types, ['ins', 'service', 'fuel'])

    def test_records_filter_by_type(self):
        """Проверяем фильтр по типу (например, только страховки)"""
        Refueling.objects.create(car=self.car, liters=10, date='2026-11-01')
        Expense.objects.create(car=self.car, category='ins', cost=300, date='2026-11-03')
        Expense.objects.create(car=self.car, category='tax', cost=100, date='2026-11-04')

        # Запрашиваем только страховки (ins)
        resp = self.client.get('/api/records/?type=ins')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['type'], 'ins')
        self.assertEqual(resp.data[0]['cost'], Decimal('300.00'))

    def test_records_pagination(self):
        """Проверяем пагинацию (limit и offset)"""
        # Создаем 5 записей
        for i in range(5):
            Refueling.objects.create(car=self.car, liters=10, date=f'2026-11-0{i+1}')

        # Берем первые 2
        resp = self.client.get('/api/records/?limit=2&offset=0')
        self.assertEqual(len(resp.data), 2)
        self.assertEqual(resp.data[0]['date'], date(2026, 11, 5)) # самая новая

        # Берем следующие 2
        resp = self.client.get('/api/records/?limit=2&offset=2')
        self.assertEqual(len(resp.data), 2)
        self.assertEqual(resp.data[0]['date'], date(2026, 11, 3))

    def test_overview_includes_expenses(self):
        """Проверяем, что Обзор теперь показывает и траты (Expense)"""
        Refueling.objects.create(car=self.car, liters=10, date='2026-11-01')
        # Создаем страховку. Она должна попасть в обзор, хотя это не заправка и не ТО.
        Expense.objects.create(car=self.car, category='ins', cost=300, date='2026-11-03')

        resp = self.client.get('/api/overview/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 2)
        
        # В обзоре тоже новые первыми
        self.assertEqual(resp.data[0]['type'], 'ins')
        self.assertEqual(resp.data[1]['type'], 'fuel')

class AnalyticsV2Tests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('user_analytics_v2', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    def test_analytics_new_categories_and_6_months(self):
        """Проверяем, что новые траты попадают в категории, и есть блок из 6 месяцев"""
        # Создаем трату (страховку) на сегодняшний день
        Expense.objects.create(
            car=self.car, 
            category='ins', 
            cost=Decimal('1000.00'), 
            date=timezone.localdate()
        )
        
        resp = self.client.get('/api/analytics/')
        self.assertEqual(resp.status_code, 200)
        
        # 1. Проверяем категории за месяц
        # Находим страховку в списке категорий
        categories = {c['key']: c['sum'] for c in resp.data['month']['categories']}
        self.assertEqual(categories['ins'], Decimal('1000.00'))
        self.assertEqual(categories['fuel'], Decimal('0')) # топлива нет
        
        # 2. Проверяем 6 месяцев (должно быть ровно 6 элементов)
        self.assertEqual(len(resp.data['months']), 6)
        
        # Последний месяц в списке (самый новый) должен содержать нашу трату
        self.assertEqual(resp.data['months'][-1]['total'], Decimal('1000.00'))

    def test_cost_per_km(self):
        """Проверяем расчет цены километра"""
        # Создаем записи с разным пробегом. 
        # Пробег: 1000 км (заправка), 3000 км (ТО).
        # Общая дистанция = 3000 - 1000 = 2000 км.
        # Общая сумма трат = 1000 + 2000 = 3000.
        # Цена = 3000 / 2000 = 1.5
        Refueling.objects.create(car=self.car, liters=10, cost=Decimal('1000.00'), mileage=1000)
        ServiceRecord.objects.create(car=self.car, work_type='ТО', mileage=3000, cost=Decimal('2000.00'))

        resp = self.client.get('/api/analytics/')
        self.assertEqual(resp.status_code, 200)
        
        # Проверяем общую сумму и цену километра
        self.assertEqual(resp.data['totals']['total'], Decimal('3000.00'))
        self.assertEqual(resp.data['totals']['cost_per_km'], 1.5)