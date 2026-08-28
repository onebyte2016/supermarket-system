from rest_framework import serializers

from .models import Payment, Sale, SaleLine, Till, TillSession


class TillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Till
        fields = "__all__"


class TillSessionSerializer(serializers.ModelSerializer):
    expected_float = serializers.ReadOnlyField()

    class Meta:
        model = TillSession
        fields = [
            "id", "till", "branch", "cashier", "opening_float", "closing_float",
            "opened_at", "closed_at", "is_open", "expected_float",
        ]
        read_only_fields = ["opened_at", "closed_at", "is_open"]


class SaleLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = SaleLine
        fields = ["id", "item", "quantity", "unit_price", "discount_amount", "unit_cost"]
        read_only_fields = ["unit_cost"]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ["id", "tender_type", "amount"]


class SaleSerializer(serializers.ModelSerializer):
    lines = SaleLineSerializer(many=True)
    payments = PaymentSerializer(many=True)
    total_amount = serializers.ReadOnlyField()

    class Meta:
        model = Sale
        fields = [
            "id", "branch", "till_session", "cashier", "status",
            "created_at", "completed_at", "posted", "lines", "payments", "total_amount",
        ]
        read_only_fields = ["status", "created_at", "completed_at", "posted"]

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        payments_data = validated_data.pop("payments")
        sale = Sale.objects.create(**validated_data)
        for line in lines_data:
            SaleLine.objects.create(sale=sale, **line)
        for payment in payments_data:
            Payment.objects.create(sale=sale, **payment)
        return sale
