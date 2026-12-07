from rest_framework import viewsets
from .models import ServiceRecord
from .serializers import ServiceRecordSerializer
from apps.cars.utils import get_current_car


class ServiceRecordViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceRecordSerializer

    def get_queryset(self):
        return ServiceRecord.objects.filter(car__owner=self.request.user)

    def perform_create(self, serializer):
        car = get_current_car(self.request.user)
        serializer.save(car=car)