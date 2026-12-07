from django.contrib.auth.models import User
from rest_framework.test import APITestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
import tempfile
import shutil

from apps.cars.models import Car
from .models import Expense

from PIL import Image
from io import BytesIO

MEDIA_ROOT = tempfile.mkdtemp()

class ExpenseTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('testuser', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    def test_requires_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get('/api/expenses/').status_code, 401)

    def test_create_all_categories(self):
        for category in ['ins', 'tax', 'tires', 'other']:
            data = {'category': category, 'cost': '1000.00', 'date': '2026-11-10'}
            resp = self.client.post('/api/expenses/', data)
            self.assertEqual(resp.status_code, 201)
            self.assertEqual(resp.data['category'], category)

    def test_valid_until_validation(self):
        data = {'category': 'ins', 'cost': '1500.00', 'date': '2026-11-10', 'valid_until': '2026-11-09'}
        resp = self.client.post('/api/expenses/', data)
        self.assertEqual(resp.status_code, 400)
        self.assertIn('valid_until', resp.data)

    def test_delete_expense(self):
        expense = Expense.objects.create(car=self.car, category='tax', cost=500)
        resp = self.client.delete(f'/api/expenses/{expense.id}/')
        self.assertEqual(resp.status_code, 204)
        self.assertEqual(Expense.objects.count(), 0)

    def test_other_users_records_not_included(self):
        other = User.objects.create_user('other', password='pass12345')
        other_car = Car.objects.create(owner=other, brand='Audi', model='A4', year=2015)
        Expense.objects.create(car=other_car, category='tax', cost=500)
        Expense.objects.create(car=self.car, category='ins', cost=1000)

        resp = self.client.get('/api/expenses/')
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['category'], 'ins')


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ExpenseReceiptTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('testuser_receipt', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def test_upload_receipt(self):
        image = Image.new('RGB', (100, 100), color='red')
        file_obj = BytesIO()
        image.save(file_obj, format='JPEG')
        file_obj.seek(0)
        file = SimpleUploadedFile("cheque.jpg", file_obj.read(), content_type="image/jpeg")
        data = {'category': 'ins', 'cost': '1500.00', 'date': '2026-11-10', 'receipt': file}
        resp = self.client.post('/api/expenses/', data, format='multipart')
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(resp.data['has_receipt'])
        self.assertIsNotNone(resp.data['receipt'])

    def test_reject_oversized_file(self):
        big_content = b"x" * (5 * 1024 * 1024 + 100)
        file = SimpleUploadedFile("big.jpg", big_content, content_type="image/jpeg")
        data = {'category': 'ins', 'cost': '100', 'receipt': file}
        resp = self.client.post('/api/expenses/', data, format='multipart')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('receipt', resp.data)

    def test_reject_wrong_format(self):
        file = SimpleUploadedFile("document.txt", b"hello", content_type="text/plain")
        data = {'category': 'ins', 'cost': '100', 'receipt': file}
        resp = self.client.post('/api/expenses/', data, format='multipart')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('receipt', resp.data)