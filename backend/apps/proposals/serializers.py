from decimal import Decimal

from rest_framework import serializers

from apps.approvals.models import ApprovalWorkflow
from apps.approvals.serializers import ApprovalDecisionSerializer, ApprovalInstanceSerializer
from apps.rfqs.models import QuotationLine
from apps.tenders.models import TenderItem

from .models import (
    CommercialProposal,
    CommercialProposalLine,
    ComplianceItem,
    ProposalGenerationJob,
    TechnicalProposal,
)
from .services import create_commercial_proposal, create_technical_proposal


class CommercialLineInputSerializer(serializers.Serializer):
    tender_item = serializers.PrimaryKeyRelatedField(queryset=TenderItem.objects.all())
    source_quotation_line = serializers.PrimaryKeyRelatedField(
        queryset=QuotationLine.objects.all(), allow_null=True, required=False
    )
    quantity = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0.0001"), required=False
    )
    supplier_unit_cost = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), required=False
    )
    freight_unit = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), default=0
    )
    customs_unit = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), default=0
    )
    tax_unit = serializers.DecimalField(max_digits=18, decimal_places=4, min_value=Decimal("0"), default=0)
    other_cost_unit = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), default=0
    )
    markup_percent = serializers.DecimalField(
        max_digits=9, decimal_places=4, min_value=Decimal("0"), default=0
    )
    discount_unit = serializers.DecimalField(
        max_digits=18, decimal_places=4, min_value=Decimal("0"), default=0
    )
    manual_override_reason = serializers.CharField(required=False, allow_blank=True, max_length=500)


class CommercialLineSerializer(serializers.ModelSerializer):
    tender_line_number = serializers.IntegerField(source="tender_item.line_number", read_only=True)
    landed_unit_cost = serializers.DecimalField(max_digits=18, decimal_places=4, read_only=True)
    selling_unit_price = serializers.DecimalField(max_digits=18, decimal_places=4, read_only=True)
    line_total = serializers.DecimalField(max_digits=22, decimal_places=4, read_only=True)

    class Meta:
        model = CommercialProposalLine
        fields = [
            "id",
            "tender_item",
            "tender_line_number",
            "source_quotation_line",
            "description_snapshot",
            "quantity",
            "unit_of_measure_snapshot",
            "supplier_unit_cost",
            "freight_unit",
            "customs_unit",
            "tax_unit",
            "other_cost_unit",
            "landed_unit_cost",
            "markup_percent",
            "discount_unit",
            "selling_unit_price",
            "line_total",
            "manual_override_reason",
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        request = self.context.get("request")
        if not request or not request.user.has_perm("proposals.view_proposal_cost"):
            for field in [
                "supplier_unit_cost",
                "freight_unit",
                "customs_unit",
                "tax_unit",
                "other_cost_unit",
                "landed_unit_cost",
                "markup_percent",
                "discount_unit",
                "manual_override_reason",
            ]:
                data.pop(field, None)
        return data


class CommercialProposalSerializer(serializers.ModelSerializer):
    tender_number = serializers.CharField(source="tender.number", read_only=True)
    tender_title = serializers.CharField(source="tender.title", read_only=True)
    lines = CommercialLineInputSerializer(many=True, write_only=True, required=False)
    line_details = CommercialLineSerializer(source="lines", many=True, read_only=True)
    total_amount = serializers.DecimalField(max_digits=24, decimal_places=4, read_only=True)
    approval_detail = ApprovalInstanceSerializer(source="approval", read_only=True)

    class Meta:
        model = CommercialProposal
        fields = [
            "id",
            "tender",
            "tender_number",
            "tender_title",
            "source_rfq",
            "version",
            "revision_reason",
            "currency",
            "valid_until",
            "delivery_terms",
            "payment_terms",
            "exclusions",
            "customer_notes",
            "internal_notes",
            "status",
            "approval",
            "approval_detail",
            "lines",
            "line_details",
            "total_amount",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "version",
            "status",
            "approval",
            "approval_detail",
            "line_details",
            "total_amount",
            "created_at",
            "updated_at",
        ]

    def validate_currency(self, value):
        return value.upper()

    def validate_source_rfq(self, value):
        tender_id = self.initial_data.get("tender")
        if value and tender_id and str(value.tender_id) != str(tender_id):
            raise serializers.ValidationError("Source RFQ must belong to the proposal tender.")
        return value

    def create(self, validated_data):
        lines = validated_data.pop("lines", [])
        return create_commercial_proposal(
            actor=self.context["request"].user, data=validated_data, line_data=lines
        )

    def update(self, instance, validated_data):
        if instance.status != CommercialProposal.Status.DRAFT:
            raise serializers.ValidationError("Only draft proposal metadata can be edited.")
        if validated_data.pop("lines", None) is not None:
            raise serializers.ValidationError(
                {"lines": "Create a new proposal version to replace the pricing snapshot."}
            )
        validated_data.pop("tender", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.updated_by = self.context["request"].user
        instance.save()
        return instance


class ComplianceInputSerializer(serializers.Serializer):
    tender_item = serializers.PrimaryKeyRelatedField(queryset=TenderItem.objects.all())
    response = serializers.CharField()
    compliance_status = serializers.ChoiceField(choices=ComplianceItem.ComplianceStatus.choices)
    deviation = serializers.CharField(required=False, allow_blank=True)
    evidence_reference = serializers.CharField(required=False, allow_blank=True)


class ComplianceItemSerializer(serializers.ModelSerializer):
    tender_line_number = serializers.IntegerField(source="tender_item.line_number", read_only=True)

    class Meta:
        model = ComplianceItem
        fields = [
            "id",
            "tender_item",
            "tender_line_number",
            "requirement_snapshot",
            "response",
            "compliance_status",
            "deviation",
            "evidence_reference",
        ]


class TechnicalProposalSerializer(serializers.ModelSerializer):
    tender_number = serializers.CharField(source="tender.number", read_only=True)
    tender_title = serializers.CharField(source="tender.title", read_only=True)
    compliance_items = ComplianceInputSerializer(many=True, write_only=True, required=False)
    compliance_details = ComplianceItemSerializer(source="compliance_items", many=True, read_only=True)
    approval_detail = ApprovalInstanceSerializer(source="approval", read_only=True)

    class Meta:
        model = TechnicalProposal
        fields = [
            "id",
            "tender",
            "tender_number",
            "tender_title",
            "version",
            "revision_reason",
            "scope_of_supply",
            "assumptions",
            "exclusions",
            "deviations_summary",
            "status",
            "approval",
            "approval_detail",
            "compliance_items",
            "compliance_details",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "version",
            "status",
            "approval",
            "approval_detail",
            "compliance_details",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        items = validated_data.pop("compliance_items", [])
        return create_technical_proposal(
            actor=self.context["request"].user, data=validated_data, compliance_data=items
        )

    def update(self, instance, validated_data):
        if instance.status != TechnicalProposal.Status.DRAFT:
            raise serializers.ValidationError("Only draft proposal metadata can be edited.")
        if validated_data.pop("compliance_items", None) is not None:
            raise serializers.ValidationError(
                {"compliance_items": "Create a new proposal version to replace the compliance snapshot."}
            )
        validated_data.pop("tender", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.updated_by = self.context["request"].user
        instance.save()
        return instance


class ApprovalRequestSerializer(serializers.Serializer):
    workflow = serializers.PrimaryKeyRelatedField(queryset=ApprovalWorkflow.objects.filter(is_active=True))


class ProposalDecisionSerializer(ApprovalDecisionSerializer):
    pass


class GenerationJobSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProposalGenerationJob
        fields = [
            "id",
            "proposal_type",
            "proposal_id",
            "status",
            "idempotency_key",
            "output_document_version_id",
            "manifest",
            "error_message",
            "started_at",
            "completed_at",
            "created_at",
        ]
