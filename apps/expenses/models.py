from django.db import models
from django.utils import timezone
from apps.cars.models import Car


class Expense(models.Model):
    class Category(models.TextChoices):
        INS = 'ins', 'Страховка'
        TAX = 'tax', 'Налог'
        TIRES = 'tires', 'Шины'
        OTHER = 'other', 'Другое'

    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name='expenses')
    category = models.CharField('Категория', max_length=10, choices=Category.choices)
    date = models.DateField('Дата', default=timezone.localdate)
    cost = models.DecimalField('Сумма', max_digits=10, decimal_places=2)
    mileage = models.PositiveIntegerField('Пробег, км', null=True, blank=True)
    description = models.CharField('Описание', max_length=255, blank=True)
    valid_until = models.DateField('Действует до', null=True, blank=True)
    receipt = models.ImageField('Фото чека', upload_to='receipts/%Y/%m/', null=True, blank=True)
    created_at = models.DateTimeField('Добавлено', auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'{self.get_category_display()} {self.date} ({self.cost})'