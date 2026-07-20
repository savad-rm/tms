from rest_framework import serializers

from .models import (
    CustomerOrder,
    CustomerOrderLine,
    FulfillmentStatusHistory,
    InvoiceEvidence,
    Shipment,
    ShipmentLine,
    SupplierOrder,
    SupplierOrderLine,
    TenderClosure,
)
from .services import create_customer_order, create_invoice_evidence, create_shipment, create_supplier_order


class CustomerOrderLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerOrderLine
        fields = [
            "id",
            "tender_item",
            "line_number",
            "description_snapshot",
            "quantity",
            "unit_of_measure_snapshot",
            "unit_price",
            "line_total",
        ]
        read_only_fields = [
            "id",
            "line_number",
            "description_snapshot",
            "unit_of_measure_snapshot",
            "line_total",
        ]


class CustomerOrderSerializer(serializers.ModelSerializer):
    lines = CustomerOrderLineSerializer(many=True)
    tender_number = serializers.CharField(source="tender.number", read_only=True)
    total_amount = serializers.DecimalField(max_digits=18, decimal_places=4, read_only=True)

    class Meta:
        model = CustomerOrder
        fields = "__all__"
        read_only_fields = ["id", "number", "status", "created_by", "updated_by", "created_at", "updated_at"]

    def create(self, validated_data):
        lines = validated_data.pop("lines")
        return create_customer_order(actor=self.context["request"].user, data=validated_data, line_data=lines)


class SupplierOrderLineSerializer(serializers.ModelSerializer):
    description = serializers.CharField(source="customer_order_line.description_snapshot", read_only=True)

    class Meta:
        model = SupplierOrderLine
        fields = ["id", "customer_order_line", "line_number", "description", "quantity", "unit_price"]
        read_only_fields = ["id", "line_number", "description"]


class SupplierOrderSerializer(serializers.ModelSerializer):
    lines = SupplierOrderLineSerializer(many=True)
    customer_order_number = serializers.CharField(source="customer_order.number", read_only=True)
    tender_number = serializers.CharField(source="customer_order.tender.number", read_only=True)
    supplier_name = serializers.CharField(source="supplier.legal_name", read_only=True)

    class Meta:
        model = SupplierOrder
        fields = "__all__"
        read_only_fields = [
            "id",
            "number",
            "status",
            "approved_at",
            "issued_at",
            "acknowledged_at",
            "supplier_acknowledgement_reference",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        lines = validated_data.pop("lines")
        return create_supplier_order(actor=self.context["request"].user, data=validated_data, line_data=lines)


class SupplierOrderTransitionSerializer(serializers.Serializer):
    target_status = serializers.ChoiceField(choices=SupplierOrder.Status.choices)
    reason = serializers.CharField(required=False, allow_blank=True)
    acknowledgement_reference = serializers.CharField(required=False, allow_blank=True, max_length=160)


class ShipmentLineSerializer(serializers.ModelSerializer):
    description = serializers.CharField(
        source="supplier_order_line.customer_order_line.description_snapshot", read_only=True
    )

    class Meta:
        model = ShipmentLine
        fields = ["id", "supplier_order_line", "description", "quantity"]
        read_only_fields = ["id", "description"]


class ShipmentSerializer(serializers.ModelSerializer):
    lines = ShipmentLineSerializer(many=True)
    supplier_order_number = serializers.CharField(source="supplier_order.number", read_only=True)
    tender_number = serializers.CharField(
        source="supplier_order.customer_order.tender.number", read_only=True
    )

    class Meta:
        model = Shipment
        fields = "__all__"
        read_only_fields = [
            "id",
            "number",
            "status",
            "dispatched_at",
            "delivered_at",
            "inspected_at",
            "proof_of_delivery",
            "inspection_result",
            "inspection_notes",
            "exception_notes",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        lines = validated_data.pop("lines")
        return create_shipment(actor=self.context["request"].user, data=validated_data, line_data=lines)


class ShipmentTransitionSerializer(serializers.Serializer):
    target_status = serializers.ChoiceField(choices=Shipment.Status.choices)
    reason = serializers.CharField(required=False, allow_blank=True)
    proof_of_delivery = serializers.PrimaryKeyRelatedField(
        queryset=__import__(
            "apps.documents.models", fromlist=["DocumentVersion"]
        ).DocumentVersion.objects.all(),
        required=False,
        allow_null=True,
    )
    inspection_result = serializers.ChoiceField(
        choices=Shipment.InspectionResult.choices, required=False, allow_blank=True
    )
    inspection_notes = serializers.CharField(required=False, allow_blank=True)
    exception_notes = serializers.CharField(required=False, allow_blank=True)


class InvoiceEvidenceSerializer(serializers.ModelSerializer):
    customer_order_number = serializers.CharField(source="customer_order.number", read_only=True)
    tender_number = serializers.CharField(source="customer_order.tender.number", read_only=True)

    class Meta:
        model = InvoiceEvidence
        fields = "__all__"
        read_only_fields = [
            "id",
            "status",
            "acknowledgement_reference",
            "payment_reference",
            "payment_document",
            "paid_at",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        return create_invoice_evidence(actor=self.context["request"].user, validated_data=validated_data)


class InvoiceTransitionSerializer(serializers.Serializer):
    target_status = serializers.ChoiceField(choices=InvoiceEvidence.Status.choices)
    acknowledgement_reference = serializers.CharField(required=False, allow_blank=True, max_length=160)
    payment_reference = serializers.CharField(required=False, allow_blank=True, max_length=160)
    payment_document = serializers.PrimaryKeyRelatedField(
        queryset=__import__(
            "apps.documents.models", fromlist=["DocumentVersion"]
        ).DocumentVersion.objects.all(),
        required=False,
        allow_null=True,
    )


class FulfillmentStatusHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.display_name", read_only=True)

    class Meta:
        model = FulfillmentStatusHistory
        fields = "__all__"


class ClosureCommandSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=2000)


class TenderClosureSerializer(serializers.ModelSerializer):
    tender_number = serializers.CharField(source="tender.number", read_only=True)

    class Meta:
        model = TenderClosure
        fields = "__all__"
