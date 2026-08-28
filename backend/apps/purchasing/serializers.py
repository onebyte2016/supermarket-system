from rest_framework import serializers

from .models import (
    GoodsReceipt, GoodsReceiptLine, PurchaseOrder, PurchaseOrderLine, Supplier, SupplierPayment,
)


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = "__all__"


class PurchaseOrderLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = PurchaseOrderLine
        fields = ["id", "item", "quantity", "unit_cost"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    lines = PurchaseOrderLineSerializer(many=True)

    class Meta:
        model = PurchaseOrder
        fields = ["id", "supplier", "branch", "status", "created_at", "created_by", "lines"]
        read_only_fields = ["created_at", "created_by"]

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        validated_data["created_by"] = self.context["request"].user
        po = PurchaseOrder.objects.create(**validated_data)
        for line in lines_data:
            PurchaseOrderLine.objects.create(purchase_order=po, **line)
        return po


class GoodsReceiptLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = GoodsReceiptLine
        fields = ["id", "item", "quantity", "unit_cost"]


class GoodsReceiptSerializer(serializers.ModelSerializer):
    lines = GoodsReceiptLineSerializer(many=True)

    class Meta:
        model = GoodsReceipt
        fields = ["id", "purchase_order", "branch", "received_at", "received_by", "posted", "lines"]
        read_only_fields = ["received_at", "received_by", "posted"]

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        validated_data["received_by"] = self.context["request"].user
        receipt = GoodsReceipt.objects.create(**validated_data)
        for line in lines_data:
            GoodsReceiptLine.objects.create(receipt=receipt, **line)
        return receipt


class SupplierPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierPayment
        fields = "__all__"
        read_only_fields = ["paid_at", "posted"]
