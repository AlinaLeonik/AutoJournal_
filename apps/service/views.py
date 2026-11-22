from rest_framework import viewsets
from .models import ServiceRecord
from .serializers import ServiceRecordSerializer


class ServiceRecordViewSet(viewsets.ModelViewSet):
    serializer_class = ServiceRecordSerializer

    def get_queryset(self):
        return ServiceRecord.objects.filter(car__owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(car=self.request.user.car)