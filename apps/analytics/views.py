from decimal import Decimal
from django.db.models import Sum
from django.utils import timezone
from datetime import date
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cars.utils import get_current_car
from apps.cars.services import get_current_mileage, get_avg_consumption
from .records import get_unified_records


def get_expenses_sum(car, **date_filter):
    """Считает сумму трат (всех категорий, кроме fuel и service) за период."""
    expenses = car.expenses.filter(**date_filter).aggregate(s=Sum('cost'))['s'] or Decimal('0')
    return expenses

def summarize(car, **date_filter):
    """Сумма трат и доля каждой категории за период."""
    fuel = car.refuelings.filter(**date_filter).aggregate(s=Sum('cost'))['s'] or Decimal('0')
    service = car.services.filter(**date_filter).aggregate(s=Sum('cost'))['s'] or Decimal('0')
    
    expenses = car.expenses.filter(**date_filter)
    ins = expenses.filter(category='ins').aggregate(s=Sum('cost'))['s'] or Decimal('0')
    tax = expenses.filter(category='tax').aggregate(s=Sum('cost'))['s'] or Decimal('0')
    tires = expenses.filter(category='tires').aggregate(s=Sum('cost'))['s'] or Decimal('0')
    other = expenses.filter(category='other').aggregate(s=Sum('cost'))['s'] or Decimal('0')
    
    total = fuel + service + ins + tax + tires + other

    def percent(value):
        return round(float(value / total * 100), 1) if total else 0

    return {
        'total': total,
        'categories': [
            {'key': 'fuel', 'name': 'Заправки', 'sum': fuel, 'percent': percent(fuel)},
            {'key': 'service', 'name': 'ТО', 'sum': service, 'percent': percent(service)},
            {'key': 'ins', 'name': 'Страховка', 'sum': ins, 'percent': percent(ins)},
            {'key': 'tax', 'name': 'Налог', 'sum': tax, 'percent': percent(tax)},
            {'key': 'tires', 'name': 'Шины', 'sum': tires, 'percent': percent(tires)},
            {'key': 'other', 'name': 'Другое', 'sum': other, 'percent': percent(other)},
        ],
    }

def get_months_summary(car, today):
    """Возвращает список последних 6 месяцев с суммами."""
    months_data = []
    year = today.year
    month = today.month
    
    for _ in range(6):
        month_sum = summarize(car, date__year=year, date__month=month)['total']
        months_data.append({
            'month': f"{year}-{month:02d}", # формат 2026-11
            'total': month_sum
        })
        
        month -= 1
        if month == 0:
            month = 12
            year -= 1
            
    months_data.reverse()
    return months_data

def get_cost_per_km(car):
    """Считает стоимость одного километра."""
    total_sum = summarize(car)['total']
    
    # 2. Разница между макс и мин пробегом
    # Получаем все пробеги из записей (заправки, ТО, траты)
    mileage_values = []
    mileage_values += [m for m in car.refuelings.exclude(mileage=None).values_list('mileage', flat=True)]
    mileage_values += [m for m in car.services.values_list('mileage', flat=True)]
    mileage_values += [m for m in car.expenses.exclude(mileage=None).values_list('mileage', flat=True)]
    
    if not mileage_values:
        return None
        
    max_km = max(mileage_values)
    min_km = min(mileage_values)
    distance = max_km - min_km
    
    if distance <= 0:
        return None
        
    return round(float(total_sum / distance), 2)


class AnalyticsView(APIView):
    """Траты за месяц, год, 6 месяцев и цена километра."""

    def get(self, request):
        car = get_current_car(request.user)
        today = timezone.localdate()
        
        def parse_int(value, name, minimum, maximum, default):
            if value is None:
                return default
            try:
                number = int(value)
            except (TypeError, ValueError):
                raise ValidationError({name: 'Должно быть целым числом'}) # Выдаем 400
            if not minimum <= number <= maximum:
                raise ValidationError({name: f'Допустимо от {minimum} до {maximum}'})
            return number

        year = parse_int(request.query_params.get('year'), 'year', 2000, 2100, today.year)
        month = parse_int(request.query_params.get('month'), 'month', 1, 12, today.month)

        return Response({
            'period': {'year': year, 'month': month},
            'month': summarize(car, date__year=year, date__month=month),
            'year': summarize(car, date__year=year),
            'months': get_months_summary(car, today),
            'totals': {
                'total': summarize(car)['total'],
                'avg_consumption': get_avg_consumption(car),
                'cost_per_km': get_cost_per_km(car),
            }
        })

class OverviewView(APIView):
    """Последние 5 записей из всех таблиц: GET /api/overview/"""

    def get(self, request):
        car = get_current_car(request.user)
        # Берем 5 последних записей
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