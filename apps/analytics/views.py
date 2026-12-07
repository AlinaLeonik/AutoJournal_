from decimal import Decimal
from django.db.models import Sum
from django.utils import timezone
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cars.utils import get_current_car
from .records import get_unified_records

LIMIT = 5


class OverviewView(APIView):
    """Последние 5 записей из всех таблиц: GET /api/overview/"""

    def get(self, request):
        car = get_current_car(request.user)
        records = get_unified_records(car, record_type='all', limit=5, offset=0)
        return Response(records)


class RecordsView(APIView):
    """Единый список записей с фильтрами: GET /api/records/?type=all&limit=50&offset=0"""

    def get(self, request):
        car = get_current_car(request.user)
        
        record_type = request.query_params.get('type', 'all')
        
        try:
            limit = int(request.query_params.get('limit', 50))
            offset = int(request.query_params.get('offset', 0))
        except ValueError:
            raise ValidationError('Параметры limit и offset должны быть числами')

        records = get_unified_records(car, record_type, limit, offset)
        return Response(records)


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
    # TODO: Добавить расходы (expenses) из D2 в эту сумму, когда будем делать D6
    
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