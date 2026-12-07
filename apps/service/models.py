from django.db import models
from django.utils import timezone
from apps.cars.models import Car


class ServiceRecord(models.Model):
    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name='services')
    date = models.DateField('Дата', default=timezone.localdate)
    work_type = models.CharField('Вид работ', max_length=200)  
    mileage = models.PositiveIntegerField('Пробег при замене, км')
    cost = models.DecimalField('Сумма', max_digits=10, decimal_places=2)
    comment = models.TextField('Комментарий', blank=True)
    receipt = models.ImageField('Фото чека', upload_to='receipts/%Y/%m/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']
