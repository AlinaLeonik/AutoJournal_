from django.utils import timezone

def get_unified_records(car, record_type='all', limit=50, offset=0):
    """
    Собирает записи из трех таблиц в один список.
    record_type: 'all', 'fuel', 'service', 'ins', 'tax', 'tires', 'other'
    """
    items = []

    if record_type in ['all', 'fuel']:
        for r in car.refuelings.all():
            items.append({
                'type': 'fuel',
                'id': r.id,
                'title': f'Заправка {r.get_fuel_type_display()}'.strip(),
                'date': r.date,
                'created_at': r.created_at,
                'mileage': r.mileage,
                'liters': r.liters,
                'cost': r.cost,
                'valid_until': None,
                'has_receipt': bool(r.receipt),
                'receipt': r.receipt.url if r.receipt else None,
            })

    if record_type in ['all', 'service']:
        for s in car.services.all():
            items.append({
                'type': 'service',
                'id': s.id,
                'title': s.work_type,
                'date': s.date,
                'created_at': s.created_at,
                'mileage': s.mileage,
                'liters': None,
                'cost': s.cost,
                'valid_until': None,
                'has_receipt': bool(s.receipt),
                'receipt': s.receipt.url if s.receipt else None,
            })

    expense_types = ['ins', 'tax', 'tires', 'other']
    if record_type == 'all' or record_type in expense_types:
        expenses = car.expenses.all()
        if record_type != 'all':
            expenses = expenses.filter(category=record_type)
            
        for e in expenses:
            items.append({
                'type': e.category,  # 'ins', 'tax', 'tires', 'other'
                'id': e.id,
                'title': e.description or e.get_category_display(),
                'date': e.date,
                'created_at': e.created_at,
                'mileage': e.mileage,
                'liters': None,
                'cost': e.cost,
                'valid_until': e.valid_until,
                'has_receipt': bool(e.receipt),
                'receipt': e.receipt.url if e.receipt else None,
            })

    items.sort(key=lambda x: (x['date'], x['created_at']), reverse=True)

    return items[offset:offset+limit]