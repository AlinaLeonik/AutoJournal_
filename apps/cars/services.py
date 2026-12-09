from decimal import Decimal

from django.db.models import Sum

from .models import Car


def get_current_mileage(car: Car) -> int:
    """Текущий пробег: максимум среди начального, заправок, ТО и прочих трат."""
    values: list[int] = [car.start_mileage]
    values += list(
        car.refuelings.exclude(mileage=None).values_list('mileage', flat=True)
    )
    values += list(car.services.values_list('mileage', flat=True))
    values += list(
        car.expenses.exclude(mileage=None).values_list('mileage', flat=True)
    )
    return max(values)


def get_avg_consumption(car: Car) -> Decimal | None:
    """Средний расход, л/100 км. None, если данных недостаточно."""
    rows = list(
        car.refuelings.exclude(mileage=None).exclude(liters=None).order_by('mileage')
    )
    if len(rows) < 2:
        return None

    distance: int = rows[-1].mileage - rows[0].mileage
    if distance <= 0:
        return None

    liters: Decimal = sum((r.liters for r in rows[1:]), Decimal('0'))
    return round(liters / distance * 100, 2)


def get_year_total(car: Car, year: int) -> Decimal:
    """Все траты за год: заправки, ТО и страховки, налоги, шины, прочее."""
    total = Decimal('0')
    for related in (car.refuelings, car.services, car.expenses):
        total += related.filter(date__year=year).aggregate(s=Sum('cost'))['s'] or Decimal('0')
    return total