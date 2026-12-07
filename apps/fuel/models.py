from django.db import models
from django.utils import timezone
from apps.cars.models import Car


class Refueling(models.Model):
    class FuelType(models.TextChoices):
        AI92 = 'AI92', 'АИ-92'
        AI95 = 'AI95', 'АИ-95'
        AI98 = 'AI98', 'АИ-98'
        DIESEL = 'DT', 'Дизель'
        GAS = 'GAS', 'Газ'

    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name='refuelings')
    date = models.DateField('Дата', default=timezone.localdate)
    fuel_type = models.CharField('Тип топлива', max_length=10, choices=FuelType.choices, blank=True)
    liters = models.DecimalField('Литры', max_digits=7, decimal_places=2, null=True, blank=True)
    cost = models.DecimalField('Сумма', max_digits=10, decimal_places=2, null=True, blank=True)
    mileage = models.PositiveIntegerField('Пробег, км', null=True, blank=True)
    receipt = models.ImageField('Фото чека', upload_to='receipts/%Y/%m/', null=True, blank=True)
    created_at = models.DateTimeField('Добавлено', auto_now_add=True)
    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'Заправка {self.date}'