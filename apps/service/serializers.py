from rest_framework import serializers
from .models import ServiceRecord


class ServiceRecordSerializer(serializers.ModelSerializer):
    has_receipt = serializers.SerializerMethodField()

    class Meta:
        model = ServiceRecord
        fields = (
            'id', 'date', 'work_type', 'mileage', 'cost', 'comment', 
            'receipt', 'has_receipt'
        )

    def get_has_receipt(self, obj):
        return bool(obj.receipt)

    def validate(self, attrs):
        receipt = attrs.get('receipt')
        if receipt:
            if receipt.size > 5 * 1024 * 1024:  # 5 МБ
                raise serializers.ValidationError({'receipt': 'Файл не должен превышать 5 МБ'})
            
            ext = str(receipt.name).split('.')[-1].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'webp']:
                raise serializers.ValidationError({'receipt': 'Допустимы только изображения (jpg, jpeg, png, webp)'})
                
        return attrs