from django.conf import settings
from django.db import models


class Car(models.Model):
    owner = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='car'
    )
    brand = models.CharField('Марка', max_length=50)
    model = models.CharField('Модель', max_length=50)
    year = models.PositiveSmallIntegerField('Год выпуска')
    start_mileage = models.PositiveIntegerField('Начальный пробег, км', default=0)
    plate = models.CharField('Госномер', max_length=15, blank=True, default='')
    vin = models.CharField('VIN', max_length=17, blank=True, default='')
    service_interval = models.PositiveIntegerField('Интервал ТО, км', default=10000)
    
    def __str__(self):
        return f'{self.brand} {self.model} ({self.year})'