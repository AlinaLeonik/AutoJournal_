from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from apps.cars.models import Car
from .models import Expense


class ExpenseTests(APITestCase):
    def setUp(self):
        # Создаем тестового пользователя и его машину
        self.user = User.objects.create_user('testuser', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        # Авторизуем клиент под этим пользователем
        self.client.force_authenticate(self.user)

    def test_requires_authentication(self):
        """Без токена доступ закрыт (401)"""
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get('/api/expenses/').status_code, 401)

    def test_create_all_categories(self):
        """Создание записей всех 4 категорий"""
        for category in ['ins', 'tax', 'tires', 'other']:
            data = {
                'category': category,
                'cost': '1000.00',
                'date': '2026-11-10',
            }
            resp = self.client.post('/api/expenses/', data)
            self.assertEqual(resp.status_code, 201)
            self.assertEqual(resp.data['category'], category)

    def test_valid_until_validation(self):
        """Срок действия не должен быть раньше даты записи"""
        data = {
            'category': 'ins',
            'cost': '1500.00',
            'date': '2026-11-10',
            'valid_until': '2026-11-09'  # на один день раньше!
        }
        resp = self.client.post('/api/expenses/', data)
        self.assertEqual(resp.status_code, 400)  # Ожидаем ошибку
        self.assertIn('valid_until', resp.data)

    def test_delete_expense(self):
        """Удаление записи"""
        expense = Expense.objects.create(car=self.car, category='tax', cost=500)
        resp = self.client.delete(f'/api/expenses/{expense.id}/')
        self.assertEqual(resp.status_code, 204)
        self.assertEqual(Expense.objects.count(), 0)

    def test_other_users_records_not_included(self):
        """Изоляция данных: не вижу чужие траты"""
        other = User.objects.create_user('other', password='pass12345')
        other_car = Car.objects.create(owner=other, brand='Audi', model='A4', year=2015)
        Expense.objects.create(car=other_car, category='tax', cost=500)

        # Своя запись
        Expense.objects.create(car=self.car, category='ins', cost=1000)

        resp = self.client.get('/api/expenses/')
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['category'], 'ins')