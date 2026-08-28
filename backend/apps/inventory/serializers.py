from rest_framework import serializers

from .models import Batch, Category, Item, StockLevel, StockMovement, StockTransfer, StockTransferLine


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = "__all__"


class ItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = "__all__"


class StockLevelSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="item.name", read_only=True)
    branch_code = serializers.CharField(source="branch.code", read_only=True)

    class Meta:
        model = StockLevel
        fields = ["id", "branch", "branch_code", "item", "item_name", "quantity", "average_cost"]


class BatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = Batch
        fields = "__all__"


class StockMovementSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockMovement
        fields = "__all__"
        read_only_fields = ["posted", "created_at"]

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class StockTransferLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockTransferLine
        fields = ["id", "item", "quantity", "unit_cost"]


class StockTransferSerializer(serializers.ModelSerializer):
    lines = StockTransferLineSerializer(many=True)

    class Meta:
        model = StockTransfer
        fields = ["id", "from_branch", "to_branch", "transferred_at", "posted", "lines"]
        read_only_fields = ["transferred_at", "posted"]

    def create(self, validated_data):
        lines_data = validated_data.pop("lines")
        validated_data["created_by"] = self.context["request"].user
        transfer = StockTransfer.objects.create(**validated_data)
        for line in lines_data:
            StockTransferLine.objects.create(transfer=transfer, **line)
        return transfer
