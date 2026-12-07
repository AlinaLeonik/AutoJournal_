from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
import tempfile
import shutil

from apps.cars.models import Car
from .models import ServiceRecord

from PIL import Image
from io import BytesIO

MEDIA_ROOT = tempfile.mkdtemp()

class ServiceRecordTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('alina', password='pass12345')
        self.car = Car.objects.create(owner=self.user, brand='BMW', model='e36', year=1996)
        self.client.force_authenticate(self.user)

    def test_requires_authentication(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get('/api/service-records/').status_code, 401)

    def test_date_defaults_to_today(self):
        data = {'work_type': 'Замена масла', 'mileage': 150000, 'cost': '5000.00'}
        resp = self.client.post('/api/service-records/', data)
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['date'], str(timezone.localdate()))

    def test_create_service_record(self):
        data = {'date': '2026-11-15', 'work_type': 'Замена колодок', 'mileage': 100000, 'cost': '300.00', 'comment': 'Передние'}
        resp = self.client.post('/api/service-records/', data)
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data['work_type'], 'Замена колодок')

    def test_other_users_records_not_included(self):
        other = User.objects.create_user('other', password='pass12345')
        other_car = Car.objects.create(owner=other, brand='Audi', model='A4', year=2015)
        ServiceRecord.objects.create(car=other_car, work_type='Чужая', mileage=1, cost=1)
        ServiceRecord.objects.create(car=self.car, work_type='Своя', mileage=2, cost=2)
        
        resp = self.client.get('/api/service-records/')
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['work_type'], 'Своя')


@override_settings(MEDIA_ROOT=MEDIA_ROOT)
class ServiceRecordReceiptTests(APITestCase):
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
        data = {'work_type': 'ТО', 'mileage': '1000', 'cost': '500', 'receipt': file}
        resp = self.client.post('/api/service-records/', data, format='multipart')
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(resp.data['has_receipt'])
        self.assertIsNotNone(resp.data['receipt'])

    def test_reject_oversized_file(self):
        big_content = b"x" * (5 * 1024 * 1024 + 100)
        file = SimpleUploadedFile("big.jpg", big_content, content_type="image/jpeg")
        data = {'work_type': 'ТО', 'mileage': '1000', 'cost': '500', 'receipt': file}
        resp = self.client.post('/api/service-records/', data, format='multipart')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('receipt', resp.data)

    def test_reject_wrong_format(self):
        file = SimpleUploadedFile("document.txt", b"hello", content_type="text/plain")
        data = {'work_type': 'ТО', 'mileage': '1000', 'cost': '500', 'receipt': file}
        resp = self.client.post('/api/service-records/', data, format='multipart')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('receipt', resp.data)