from rest_framework import serializers
from .models import Refueling


class RefuelingSerializer(serializers.ModelSerializer):
    price_per_liter = serializers.SerializerMethodField()

    class Meta:
        model = Refueling
        fields = ('id', 'date', 'fuel_type', 'liters', 'cost', 'mileage', 'price_per_liter')

    def get_price_per_liter(self, obj):
        if obj.liters and obj.cost:
            return round(obj.cost / obj.liters, 2)
        return None

    def validate(self, attrs):
        liters = attrs.get('liters', getattr(self.instance, 'liters', None))
        cost = attrs.get('cost', getattr(self.instance, 'cost', None))
        if not liters and not cost:
            raise serializers.ValidationError('Укажите литры или сумму')
        return attrs