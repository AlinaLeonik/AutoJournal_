from datetime import date
from io import BytesIO

from openpyxl import Workbook

from apps.cars.models import Car

HEADERS = ['Дата', 'Тип', 'Описание', 'Литры', 'Пробег, км', 'Сумма']
COLUMN_WIDTHS = [12, 12, 32, 10, 14, 14]


def collect_rows(car: Car, date_from: date | None, date_to: date | None) -> list[tuple]:
    """Заправки и ТО за период одним списком, от старых к новым."""
    fuel = car.refuelings.all()
    service = car.services.all()
    if date_from:
        fuel = fuel.filter(date__gte=date_from)
        service = service.filter(date__gte=date_from)
    if date_to:
        fuel = fuel.filter(date__lte=date_to)
        service = service.filter(date__lte=date_to)

    rows = []
    for r in fuel:
        rows.append((r.date, r.created_at, 'Заправка', r.get_fuel_type_display(),
                     r.liters, r.mileage, r.cost))
    for s in service:
        rows.append((s.date, s.created_at, 'ТО', s.work_type,
                     None, s.mileage, s.cost))

    rows.sort(key=lambda row: (row[0], row[1]))
    # время добавления нужно только для сортировки, в отчёт оно не попадает
    return [(day, kind, text, liters, mileage, cost)
            for day, _, kind, text, liters, mileage, cost in rows]


def build_report(car, date_from=None, date_to=None, categories=None):
    if categories is None:
        categories = ['fuel', 'service', 'ins', 'tax', 'tires', 'other']

    rows = []

    # Заправки
    if 'fuel' in categories:
        fuel = car.refuelings.all()
        if date_from: fuel = fuel.filter(date__gte=date_from)
        if date_to: fuel = fuel.filter(date__lte=date_to)
        for r in fuel:
            rows.append((r.date, 'Заправка', r.get_fuel_type_display(), r.liters, r.mileage, r.cost))

    # ТО
    if 'service' in categories:
        service = car.services.all()
        if date_from: service = service.filter(date__gte=date_from)
        if date_to: service = service.filter(date__lte=date_to)
        for s in service:
            rows.append((s.date, 'ТО', s.work_type, None, s.mileage, s.cost))

    expense_cats = [c for c in categories if c in ['ins', 'tax', 'tires', 'other']]
    if expense_cats:
        expenses = car.expenses.filter(category__in=expense_cats)
        if date_from: expenses = expenses.filter(date__gte=date_from)
        if date_to: expenses = expenses.filter(date__lte=date_to)
        for e in expenses:
            rows.append((e.date, e.get_category_display(), e.description, None, e.mileage, e.cost))

    # Сортируем по дате
    rows.sort(key=lambda x: x[0])

    wb = Workbook()
    ws = wb.active
    ws.title = 'Отчёт'
    ws.append(['Дата', 'Тип', 'Описание', 'Литры', 'Пробег, км', 'Сумма'])
    
    for row in rows:
        ws.append([row[0].strftime('%d.%m.%Y'), *row[1:]])
        
    total = sum((r[5] or 0) for r in rows)
    ws.append(['', '', '', '', 'Итого:', total])

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()