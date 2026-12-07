from rest_framework import serializers
from .models import Expense


class ExpenseSerializer(serializers.ModelSerializer):
    has_receipt = serializers.SerializerMethodField()

    class Meta:
        model = Expense
        fields = (
            'id', 'category', 'date', 'cost', 'mileage', 'description', 
            'valid_until', 'created_at', 'receipt', 'has_receipt'
        )

    def get_has_receipt(self, obj):
        return bool(obj.receipt)

    def validate(self, attrs):
        date = attrs.get('date', getattr(self.instance, 'date', None))
        valid_until = attrs.get('valid_until', getattr(self.instance, 'valid_until', None))
        
        if valid_until and date and valid_until < date:
            raise serializers.ValidationError({
                'valid_until': 'Срок действия не может быть раньше даты записи'
            })

        receipt = attrs.get('receipt')
        if receipt:
            if receipt.size > 5 * 1024 * 1024:
                raise serializers.ValidationError({'receipt': 'Файл не должен превышать 5 МБ'})
            
            ext = str(receipt.name).split('.')[-1].lower()
            if ext not in ['jpg', 'jpeg', 'png', 'webp']:
                raise serializers.ValidationError({'receipt': 'Допустимы только изображения'})

        return attrs