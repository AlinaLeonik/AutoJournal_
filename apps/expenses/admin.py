from django.contrib import admin
from .models import Expense


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('car', 'category', 'date', 'cost', 'mileage', 'valid_until')
    list_filter = ('category',)
    search_fields = ('description',)