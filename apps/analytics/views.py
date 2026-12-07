from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from rest_framework.exceptions import ValidationError
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cars.models import Car
from apps.cars.utils import get_current_car 

LIMIT = 5


class OverviewView(APIView):
    """Последние 5 записей из заправок и ТО: GET /api/overview/"""

    def get(self, request):
        car = get_current_car(request.user) 

        items = []

        for r in car.refuelings.order_by('-created_at')[:LIMIT]:
            items.append({
                'type': 'fuel',
                'id': r.id,
                'title': f'Заправка {r.get_fuel_type_display()}'.strip(),
                'date': r.date,
                'created_at': r.created_at,
                'liters': r.liters,
                'cost': r.cost,
                'mileage': r.mileage,
            })

        for s in car.services.order_by('-created_at')[:LIMIT]:
            items.append({
                'type': 'service',
                'id': s.id,
                'title': s.work_type,
                'date': s.date,
                'created_at': s.created_at,
                'liters': None,
                'cost': s.cost,
                'mileage': s.mileage,
            })

        items.sort(key=lambda item: item['created_at'], reverse=True)
        return Response(items[:LIMIT])


def get_user_car(user):
    try:
        return user.car
    except Car.DoesNotExist:
        raise NotFound('Автомобиль ещё не добавлен')


def parse_int(value, name, minimum, maximum):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValidationError({name: 'Должно быть целым числом'})
    if not minimum <= number <= maximum:
        raise ValidationError({name: f'Допустимо от {minimum} до {maximum}'})
    return number


def summarize(car, **date_filter):
    """Сумма трат и доля каждой категории за период."""
    fuel = car.refuelings.filter(**date_filter).aggregate(s=Sum('cost'))['s'] or Decimal('0')
    service = car.services.filter(**date_filter).aggregate(s=Sum('cost'))['s'] or Decimal('0')
    total = fuel + service

    def percent(value):
        return round(float(value / total * 100), 1) if total else 0

    return {
        'total': total,
        'categories': [
            {'key': 'fuel', 'name': 'Заправки', 'sum': fuel, 'percent': percent(fuel)},
            {'key': 'service', 'name': 'ТО', 'sum': service, 'percent': percent(service)},
        ],
    }


class AnalyticsView(APIView):
    """Траты за месяц и за год: GET /api/analytics/?year=2026&month=11"""

    def get(self, request):
        car = get_current_car(request.user) 
        today = timezone.localdate()
        year = parse_int(request.query_params.get('year', today.year), 'year', 2000, 2100)
        month = parse_int(request.query_params.get('month', today.month), 'month', 1, 12)

        return Response({
            'period': {'year': year, 'month': month},
            'month': summarize(car, date__year=year, date__month=month),
            'year': summarize(car, date__year=year),
        })