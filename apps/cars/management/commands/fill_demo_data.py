
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.cars.models import Car
from apps.fuel.models import Refueling
from apps.expenses.models import Expense
from apps.service.models import ServiceRecord


class Command(BaseCommand):
    help = 'Заполнение аккаунта демонстрационными данными'

    def add_arguments(self, parser):
        parser.add_argument('--email', required=True)

    @transaction.atomic
    def handle(self, *args, **options):
        email = options['email']
        User = get_user_model()

        user = User.objects.filter(
            username__iexact=email
        ).first()

        if user is None:
            raise CommandError(
                'Пользователь с таким логином не найден.'
            )

        # 1. Получаем или создаём автомобиль
        car = Car.objects.filter(owner=user).first()

        if car is None:
            car = Car.objects.create(
                owner=user,
                brand='Volkswagen',
                model='Passat',
                year=2019,
                start_mileage=85000,
                plate='А123ВС',
                service_interval=10000,
            )
            self.stdout.write('Создан демонстрационный автомобиль.')
        else:
            self.stdout.write('Используем существующий автомобиль.')

        today = timezone.localdate()
        base_mileage = car.start_mileage

        # 2. Заправки
        fuel_count = Refueling.objects.filter(car=car).count()
        fuel_to_add = max(0, 10 - fuel_count)

        for i in range(fuel_to_add):
            Refueling.objects.create(
                car=car,
                date=today - timedelta(days=30 * (9 - i)),
                fuel_type='AI95',
                liters=Decimal('42.00') + Decimal(i) / 2,
                cost=Decimal('2800.00') + Decimal(i * 75),
                mileage=base_mileage + 1000 * (i + 1),
            )

        # 3. Обычные расходы
        expense_count = Expense.objects.filter(car=car).count()
        expense_to_add = max(0, 10 - expense_count)

        categories = ['ins', 'tax', 'tires', 'other']

        descriptions = [
            'Оформление страховки',
            'Транспортный налог',
            'Покупка зимней резины',
            'Мойка автомобиля',
            'Плановая страховка',
            'Оплата налога',
            'Балансировка колёс',
            'Замена дворников',
            'Автомобильные аксессуары',
            'Дополнительные расходы',
        ]

        for i in range(expense_to_add):
            record_date = today - timedelta(days=30 * (9 - i))
            category = categories[i % len(categories)]

            Expense.objects.create(
                car=car,
                category=category,
                date=record_date,
                cost=Decimal('1200.00') + Decimal(i * 350),
                mileage=base_mileage + 700 * (i + 1),
                description=descriptions[i],
                valid_until=(
                    record_date + timedelta(days=365)
                    if category == 'ins' else None
                ),
            )

        # 4. Техническое обслуживание и ремонт
        service_count = ServiceRecord.objects.filter(car=car).count()
        service_to_add = max(0, 10 - service_count)

        works = [
            'Замена моторного масла и фильтров',
            'Замена воздушного фильтра',
            'Диагностика ходовой части',
            'Замена тормозных колодок',
            'Проверка аккумулятора',
            'Замена свечей зажигания',
            'Замена тормозной жидкости',
            'Обслуживание кондиционера',
            'Замена ремня привода',
            'Комплексное техническое обслуживание',
        ]

        for i in range(service_to_add):
            ServiceRecord.objects.create(
                car=car,
                date=today - timedelta(days=30 * (9 - i)),
                work_type=works[i],
                mileage=base_mileage + 1500 * (i + 1),
                cost=Decimal('2500.00') + Decimal(i * 500),
                comment='Демонстрационная запись для проверки приложения.',
            )

        # 5. Итог
        self.stdout.write(self.style.SUCCESS(
            '\nДемонстрационные данные успешно обработаны!'
        ))

        self.stdout.write(f'Аккаунт: {email}')
        self.stdout.write(f'Автомобиль: {car}')
        self.stdout.write(
            f'Заправки: {Refueling.objects.filter(car=car).count()}'
        )
        self.stdout.write(
            f'Расходы: {Expense.objects.filter(car=car).count()}'
        )
        self.stdout.write(
            f'ТО и ремонт: {ServiceRecord.objects.filter(car=car).count()}'
        )
