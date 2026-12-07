from rest_framework import generics
from .models import Car
from .serializers import CarSerializer, CarHeaderSerializer
from .utils import get_current_car 


class CarView(generics.RetrieveUpdateAPIView):
    serializer_class = CarSerializer

    def get_object(self):
        return get_current_car(self.request.user)


class CarCreateView(generics.CreateAPIView):
    serializer_class = CarSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class CarHeaderView(generics.RetrieveAPIView):
    serializer_class = CarHeaderSerializer

    def get_object(self):
        return get_current_car(self.request.user)