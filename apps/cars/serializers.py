from rest_framework import serializers
from .models import Car
from .services import get_current_mileage, get_avg_consumption


class CarSerializer(serializers.ModelSerializer):
    class Meta:
        model = Car
        fields = ('id', 'brand', 'model', 'year', 'start_mileage', 'plate', 'vin', 'service_interval')


class CarHeaderSerializer(serializers.ModelSerializer):
    mileage = serializers.SerializerMethodField()
    avg_consumption = serializers.SerializerMethodField()

    class Meta:
        model = Car
        fields = ('brand', 'model', 'year', 'mileage', 'avg_consumption', 'plate', 'vin', 'service_interval')

    def get_mileage(self, obj):
        return get_current_mileage(obj)

    def get_avg_consumption(self, obj):
        return get_avg_consumption(obj)