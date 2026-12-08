import csv
from django.http import HttpResponse
from datetime import datetime
from decimal import Decimal
from io import TextIOWrapper
from django.db import transaction
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from .generators import build_report
from apps.cars.utils import get_current_car
from apps.cars.services import get_current_mileage
from apps.analytics.records import get_unified_records
from apps.fuel.models import Refueling
from apps.service.models import ServiceRecord
from apps.expenses.models import Expense


class ReportView(APIView):
    """Скачивание Excel-отчёта."""
    def get(self, request):
        car = get_current_car(request.user)
        
        date_from = request.query_params.get('date_from')
        date_to = request.query_params.get('date_to')
        
        if date_from:
            try:
                datetime.strptime(date_from, '%Y-%m-%d')
            except ValueError:
                raise ValidationError({'date_from': 'Неверный формат даты. Используйте ГГГГ-ММ-ДД'})
        
        if date_to:
            try:
                datetime.strptime(date_to, '%Y-%m-%d')
            except ValueError:
                raise ValidationError({'date_to': 'Неверный формат даты. Используйте ГГГГ-ММ-ДД'})

        if date_from and date_to and date_from > date_to:
            raise ValidationError('Дата начала не может быть позже даты окончания')

        cats_str = request.query_params.get('categories')
        categories = cats_str.split(',') if cats_str else None

        data = build_report(car, date_from, date_to, categories)
        
        response = HttpResponse(
            data,
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = 'attachment; filename="autojournal_report.xlsx"'
        return response


class SaleReportView(APIView):
    """Отчёт для продажи автомобиля (JSON)."""
    def get(self, request):
        car = get_current_car(request.user)
        
        cats_str = request.query_params.get('categories', 'service,ins,tax,tires,other')
        categories = cats_str.split(',')
        
        valid_cats = ['fuel', 'service', 'ins', 'tax', 'tires', 'other']
        for c in categories:
            if c not in valid_cats:
                raise ValidationError(f'Неверная категория: {c}')

        all_records = get_unified_records(car, record_type='all', limit=10000, offset=0)
        
        filtered_records = [r for r in all_records if r['type'] in categories]
        
        total_sum = sum(float(r['cost'] or 0) for r in filtered_records)
        records_with_receipt = sum(1 for r in filtered_records if r['has_receipt'])

        return Response({
            'car': {
                'brand': car.brand,
                'model': car.model,
                'year': car.year,
                'plate': car.plate,
                'vin': car.vin,
                'mileage': get_current_mileage(car),
            },
            'stats': {
                'records_count': len(filtered_records),
                'records_with_receipt': records_with_receipt,
                'total_sum': total_sum,
            },
            'rows': filtered_records,
        })


class ExportCSVView(APIView):
    """Экспорт всех записей в CSV: GET /api/export/csv/"""
    def get(self, request):
        car = get_current_car(request.user)
        
        records = get_unified_records(car, record_type='all', limit=10000, offset=0)
        
        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = 'attachment; filename="autojournal_export.csv"'
        
        writer = csv.writer(response, delimiter=';')
        
        writer.writerow(['date', 'type', 'sum', 'km', 'liters', 'note'])
        
        def sanitize(val):
            if val is None:
                return ''
            val = str(val)
            if val.startswith(('=', '+', '-', '@')):
                return "'" + val
            return val

        for r in records:
            writer.writerow([
                r['date'].strftime('%d.%m.%Y'),
                r['type'],
                r['cost'] or '',
                r['mileage'] or '',
                r['liters'] or '',
                sanitize(r['title'])
            ])
            
        return response

class ImportCSVView(APIView):
    """Импорт записей из CSV-файла: POST /api/import/csv/"""
    def post(self, request):
        car = get_current_car(request.user)
        
        if 'file' not in request.FILES:
            raise ValidationError({'file': 'Файл не прикреплён'})
            
        csv_file = request.FILES['file']
        if not csv_file.name.endswith('.csv'):
            raise ValidationError({'file': 'Файл должен быть в формате CSV'})
        if csv_file.size > 2 * 1024 * 1024: # 2 МБ
            raise ValidationError({'file': 'Файл слишком большой (макс. 2 МБ)'})

        try:
            file_data = TextIOWrapper(csv_file.file, encoding='utf-8-sig')
            first_line = file_data.readline()
            file_data.seek(0)
            delimiter = ';' if ';' in first_line else ','
            
            reader = csv.DictReader(file_data, delimiter=delimiter)
            
            imported_count = 0
            errors = []
            
            with transaction.atomic():
                for row_num, row in enumerate(reader, start=2): # start=2, т.к. 1-я строка заголовки
                    try:
                        date_str = row.get('date') or row.get('дата')
                        if not date_str:
                            raise ValueError("Нет даты")
                        date_obj = datetime.strptime(date_str.strip(), '%d.%m.%Y').date()

                        cost_str = row.get('sum') or row.get('стоимость') or row.get('сумма')
                        cost = Decimal(cost_str.replace(',', '.').strip()) if cost_str else Decimal('0')

                        mileage_str = row.get('km') or row.get('пробег')
                        mileage = int(mileage_str) if mileage_str and mileage_str.strip().isdigit() else None
                        
                        liters_str = row.get('liters') or row.get('литры')
                        liters = Decimal(liters_str.replace(',', '.').strip()) if liters_str else None
                        
                        record_type = (row.get('type') or row.get('тип') or '').strip().lower()
                        note = row.get('note') or row.get('описание') or row.get('заметка') or ''

                        if record_type == 'fuel' or (liters and not record_type):
                            Refueling.objects.create(
                                car=car, date=date_obj, cost=cost, mileage=mileage, liters=liters
                            )
                        elif record_type == 'service':
                            ServiceRecord.objects.create(
                                car=car, date=date_obj, cost=cost, mileage=mileage or 0, work_type=note or 'ТО'
                            )
                        elif record_type in ['ins', 'tax', 'tires', 'other']:
                            Expense.objects.create(
                                car=car, date=date_obj, cost=cost, mileage=mileage, 
                                category=record_type, description=note
                            )
                        else:
                            Expense.objects.create(
                                car=car, date=date_obj, cost=cost, mileage=mileage, 
                                category='other', description=note
                            )
                            
                        imported_count += 1
                    except Exception as e:
                        errors.append(f"Строка {row_num}: {str(e)}")
                        if len(errors) >= 10:
                            break
                            
            return Response({
                'imported': imported_count,
                'errors': errors
            })

        except Exception as e:
            raise ValidationError({'file': f'Ошибка чтения файла: {str(e)}'})