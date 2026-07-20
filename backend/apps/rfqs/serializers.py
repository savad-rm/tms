from decimal import Decimal

from rest_framework import serializers

from apps.suppliers.models import Supplier
from apps.tenders.models import TenderItem

from .models import Quotation, QuotationLine, Rfq, RfqInvitation, RfqItem, SupplierSelection
from .services import (
    create_quotation_revision,
    create_rfq,
    update_draft_quotation,
    update_draft_rfq,
)


class RfqItemInputSerializer(serializers.Serializer):
    tender_item = serializers.PrimaryKeyRelatedField(queryset=TenderItem.objects.all())
    requested_quantity = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0.0001")
    )
    specification_notes = serializers.CharField(required=False, allow_blank=True)


class RfqItemSerializer(serializers.ModelSerializer):
    tender_line_number = serializers.IntegerField(source="tender_item.line_number", read_only=True)
    description = serializers.CharField(source="tender_item.description", read_only=True)
    unit_of_measure = serializers.CharField(source="tender_item.unit_of_measure", read_only=True)
    product_name = serializers.CharField(source="tender_item.product.name", read_only=True, allow_null=True)

    class Meta:
        model = RfqItem
        fields = [
            "id",
            "tender_item",
            "tender_line_number",
            "product_name",
            "description",
            "requested_quantity",
            "unit_of_measure",
            "specification_notes",
        ]


class RfqInvitationSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source="supplier.legal_name", read_only=True)
    supplier_code = serializers.CharField(source="supplier.code", read_only=True)

    class Meta:
        model = RfqInvitation
        fields = [
            "id",
            "supplier",
            "supplier_name",
            "supplier_code",
            "status",
            "invited_at",
            "responded_at",
            "decline_reason",
        ]


class RfqListSerializer(serializers.ModelSerializer):
    tender_number = serializers.CharField(source="tender.number", read_only=True)
    tender_title = serializers.CharField(source="tender.title", read_only=True)
    supplier_count = serializers.SerializerMethodField()
    response_count = serializers.SerializerMethodField()

    class Meta:
        model = Rfq
        fields = [
            "id",
            "number",
            "title",
            "tender",
            "tender_number",
            "tender_title",
            "response_deadline",
            "status",
            "supplier_count",
            "response_count",
            "version",
            "created_at",
        ]
        read_only_fields = ["id", "number", "status", "version", "created_at"]

    def get_supplier_count(self, obj) -> int:
        return len(obj.invitations.all())

    def get_response_count(self, obj) -> int:
        active_statuses = {Quotation.Status.SUBMITTED, Quotation.Status.SELECTED}
        return len({quote.supplier_id for quote in obj.quotations.all() if quote.status in active_statuses})


class RfqDetailSerializer(RfqListSerializer):
    items = RfqItemInputSerializer(many=True, write_only=True, required=False)
    supplier_ids = serializers.PrimaryKeyRelatedField(
        queryset=Supplier.objects.all(), many=True, write_only=True, required=False
    )
    item_details = RfqItemSerializer(source="items", many=True, read_only=True)
    invitations = RfqInvitationSerializer(many=True, read_only=True)

    class Meta(RfqListSerializer.Meta):
        fields = RfqListSerializer.Meta.fields + [
            "requested_delivery_date",
            "delivery_location",
            "commercial_requirements",
            "notes",
            "issued_at",
            "items",
            "supplier_ids",
            "item_details",
            "invitations",
            "updated_at",
        ]

    def create(self, validated_data):
        items = validated_data.pop("items", [])
        suppliers = validated_data.pop("supplier_ids", [])
        return create_rfq(
            actor=self.context["request"].user,
            data=validated_data,
            item_data=items,
            suppliers=suppliers,
        )

    def update(self, instance, validated_data):
        items = validated_data.pop("items", None)
        suppliers = validated_data.pop("supplier_ids", None)
        validated_data.pop("tender", None)
        return update_draft_rfq(
            rfq=instance,
            actor=self.context["request"].user,
            data=validated_data,
            item_data=items,
            suppliers=suppliers,
        )


class QuotationLineInputSerializer(serializers.Serializer):
    rfq_item = serializers.PrimaryKeyRelatedField(queryset=RfqItem.objects.all())
    unit_price = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), allow_null=True, required=False
    )
    offered_quantity = serializers.DecimalField(max_digits=18, decimal_places=4, min_value=Decimal("0.0001"))
    lead_time_days = serializers.IntegerField(min_value=0, allow_null=True, required=False)
    manufacturer = serializers.CharField(required=False, allow_blank=True, max_length=180)
    brand = serializers.CharField(required=False, allow_blank=True, max_length=120)
    model_number = serializers.CharField(required=False, allow_blank=True, max_length=120)
    is_compliant = serializers.BooleanField(required=False, default=True)
    deviation = serializers.CharField(required=False, allow_blank=True)
    no_quote_reason = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if attrs.get("unit_price") is None and not attrs.get("no_quote_reason", "").strip():
            raise serializers.ValidationError("Provide a unit price or a no-quote reason.")
        return attrs


class QuotationLineSerializer(serializers.ModelSerializer):
    tender_line_number = serializers.IntegerField(source="rfq_item.tender_item.line_number", read_only=True)
    description = serializers.CharField(source="rfq_item.tender_item.description", read_only=True)
    line_total = serializers.DecimalField(max_digits=22, decimal_places=4, read_only=True)

    class Meta:
        model = QuotationLine
        fields = [
            "id",
            "rfq_item",
            "tender_line_number",
            "description",
            "unit_price",
            "offered_quantity",
            "line_total",
            "lead_time_days",
            "manufacturer",
            "brand",
            "model_number",
            "is_compliant",
            "deviation",
            "no_quote_reason",
        ]


class QuotationListSerializer(serializers.ModelSerializer):
    rfq_number = serializers.CharField(source="rfq.number", read_only=True)
    supplier_name = serializers.CharField(source="supplier.legal_name", read_only=True)
    line_subtotal = serializers.DecimalField(max_digits=22, decimal_places=4, read_only=True)
    total_amount = serializers.DecimalField(max_digits=22, decimal_places=4, read_only=True)

    class Meta:
        model = Quotation
        fields = [
            "id",
            "rfq",
            "rfq_number",
            "supplier",
            "supplier_name",
            "revision",
            "supplier_reference",
            "currency",
            "quotation_date",
            "valid_until",
            "status",
            "line_subtotal",
            "freight_amount",
            "discount_amount",
            "tax_amount",
            "total_amount",
            "submitted_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "revision",
            "status",
            "line_subtotal",
            "total_amount",
            "submitted_at",
            "created_at",
        ]


class QuotationDetailSerializer(QuotationListSerializer):
    lines = QuotationLineInputSerializer(many=True, write_only=True, required=False)
    line_details = QuotationLineSerializer(source="lines", many=True, read_only=True)

    class Meta(QuotationListSerializer.Meta):
        fields = QuotationListSerializer.Meta.fields + [
            "payment_terms",
            "delivery_terms",
            "warranty_terms",
            "notes",
            "lines",
            "line_details",
            "updated_at",
        ]

    def validate_currency(self, value):
        return value.upper()

    def create(self, validated_data):
        lines = validated_data.pop("lines", [])
        return create_quotation_revision(
            actor=self.context["request"].user,
            data=validated_data,
            line_data=lines,
        )

    def update(self, instance, validated_data):
        lines = validated_data.pop("lines", None)
        return update_draft_quotation(
            quotation=instance,
            actor=self.context["request"].user,
            data=validated_data,
            line_data=lines,
        )


class SupplierSelectionCommandSerializer(serializers.Serializer):
    quotation = serializers.PrimaryKeyRelatedField(queryset=Quotation.objects.all())
    rationale = serializers.CharField(max_length=4000)


class SupplierSelectionSerializer(serializers.ModelSerializer):
    supplier = serializers.UUIDField(source="quotation.supplier_id", read_only=True)
    supplier_name = serializers.CharField(source="quotation.supplier.legal_name", read_only=True)

    class Meta:
        model = SupplierSelection
        fields = [
            "id",
            "rfq",
            "quotation",
            "supplier",
            "supplier_name",
            "rationale",
            "selected_at",
            "created_by",
        ]
