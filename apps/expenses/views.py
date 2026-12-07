from rest_framework import viewsets
from .models import Expense
from .serializers import ExpenseSerializer
from apps.cars.utils import get_current_car


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer

    def get_queryset(self):
        return Expense.objects.filter(car__owner=self.request.user)

    def perform_create(self, serializer):
        car = get_current_car(self.request.user)
        serializer.save(car=car)