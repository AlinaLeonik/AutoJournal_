from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from datetime import date
import tempfile
import shutil

from apps.cars.models import Car
from .models import Refueling
from PIL import Image
from io import BytesIO

# Временная папка для тестов картинок
MEDIA_ROOT = tempfile.mkdtemp()

class RefuelingTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    def test_requires_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get('/api/refuelings/').status_code, 401)

    def test_requires_liters_or_cost(self):
        resp = self.client.post('/api/refuelings/', {'fuel_type': 'AI95'})
        self.assertEqual(resp.status_code, 400)
        self.assertIn('Укажите литры или сумму', str(resp.data))

    def test_date_defaults_to_today(self):
        resp = self.client.post('/api/refuelings/', {'liters': '30.00'})
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['date'], str(timezone.localdate()))

    def test_accepts_only_cost(self):
        resp = self.client.post('/api/refuelings/', {'cost': '2500.00'})
        self.assertEqual(resp.status_code, 201)
        self.assertIsNone(resp.data['liters'])
        self.assertEqual(resp.data['cost'], '2500.00')

    def test_price_per_liter_calculation(self):
        resp = self.client.post('/api/refuelings/', {'liters': '10.00', 'cost': '500.00'})
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['price_per_liter'], 50.0)

    def test_other_users_records_not_included(self):
        other = User.objects.create_user('other', password='pass12345')
        other_car = Car.objects.create(owner=other, brand='Audi', model='A4', year=2015)
        Refueling.objects.create(car=other_car, liters=99)
        Refueling.objects.create(car=self.car, liters=10)

        resp = self.client.get('/api/refuelings/')
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['liters'], '10.00')


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class RefuelingReceiptTests(APITestCase):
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
        data = {'liters': '30', 'date': '2026-11-10', 'receipt': file}
        resp = self.client.post('/api/refuelings/', data, format='multipart')
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(resp.data['has_receipt'])
        self.assertIsNotNone(resp.data['receipt'])

    def test_reject_oversized_file(self):
        big_content = b"x" * (5 * 1024 * 1024 + 100)
        file = SimpleUploadedFile("big.jpg", big_content, content_type="image/jpeg")
        data = {'liters': '30', 'receipt': file}
        resp = self.client.post('/api/refuelings/', data, format='multipart')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('receipt', resp.data)

    def test_reject_wrong_format(self):
        file = SimpleUploadedFile("document.txt", b"hello", content_type="text/plain")
        data = {'liters': '30', 'receipt': file}
        resp = self.client.post('/api/refuelings/', data, format='multipart')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('receipt', resp.data)