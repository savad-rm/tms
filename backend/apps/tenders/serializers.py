from rest_framework import serializers

from .models import (
    Tender,
    TenderItem,
    TenderOutcome,
    TenderOutcomeHistory,
    TenderStatusHistory,
    TenderSubmission,
    TenderTeam,
)
from .services import create_tender


class TenderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenderItem
        fields = [
            "id",
            "line_number",
            "product",
            "description",
            "specification",
            "quantity",
            "unit_of_measure",
            "preferred_brand",
            "preferred_manufacturer",
            "status",
        ]
        read_only_fields = ["id"]


class TenderTeamSerializer(serializers.ModelSerializer):
    display_name = serializers.CharField(source="user.display_name", read_only=True)

    class Meta:
        model = TenderTeam
        fields = ["id", "user", "display_name", "responsibility"]
        read_only_fields = ["id"]


class TenderListSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source="customer.legal_name", read_only=True)
    owner_name = serializers.CharField(source="owner.display_name", read_only=True)
    item_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Tender
        fields = [
            "id",
            "number",
            "title",
            "customer",
            "customer_name",
            "department",
            "category",
            "submission_deadline",
            "owner",
            "owner_name",
            "status",
            "item_count",
            "version",
            "created_at",
        ]
        read_only_fields = ["id", "number", "status", "version", "created_at"]


class TenderDetailSerializer(TenderListSerializer):
    items = TenderItemSerializer(many=True, read_only=True)
    team = TenderTeamSerializer(many=True, read_only=True)

    class Meta(TenderListSerializer.Meta):
        fields = TenderListSerializer.Meta.fields + [
            "source",
            "published_at",
            "description",
            "loss_reason",
            "items",
            "team",
            "updated_at",
        ]

    def create(self, validated_data):
        return create_tender(actor=self.context["request"].user, validated_data=validated_data)


class TransitionSerializer(serializers.Serializer):
    target_status = serializers.ChoiceField(choices=Tender.Status.choices)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=2000)


class TenderStatusHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.display_name", read_only=True)

    class Meta:
        model = TenderStatusHistory
        fields = ["id", "from_status", "to_status", "actor", "actor_name", "reason", "occurred_at"]


class SubmissionCommandSerializer(serializers.Serializer):
    commercial_proposal = serializers.PrimaryKeyRelatedField(
        queryset=__import__(
            "apps.proposals.models", fromlist=["CommercialProposal"]
        ).CommercialProposal.objects.all()
    )
    technical_proposal = serializers.PrimaryKeyRelatedField(
        queryset=__import__(
            "apps.proposals.models", fromlist=["TechnicalProposal"]
        ).TechnicalProposal.objects.all()
    )
    channel = serializers.CharField(max_length=80)
    acknowledgement_reference = serializers.CharField(required=False, allow_blank=True, max_length=160)
    acknowledgement_received_at = serializers.DateTimeField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True)


class TenderSubmissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenderSubmission
        fields = "__all__"


class OutcomeCommandSerializer(serializers.ModelSerializer):
    class Meta:
        model = TenderOutcome
        fields = [
            "decision",
            "decision_date",
            "customer_reference",
            "award_value",
            "currency",
            "awarded_scope",
            "loss_reason",
            "comments",
        ]


class TenderOutcomeHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.display_name", read_only=True)

    class Meta:
        model = TenderOutcomeHistory
        fields = "__all__"


class TenderOutcomeSerializer(serializers.ModelSerializer):
    history = TenderOutcomeHistorySerializer(many=True, read_only=True)

    class Meta:
        model = TenderOutcome
        fields = "__all__"


class OutcomeCorrectionSerializer(OutcomeCommandSerializer):
    reason = serializers.CharField(max_length=2000, write_only=True)

    class Meta(OutcomeCommandSerializer.Meta):
        fields = OutcomeCommandSerializer.Meta.fields + ["reason"]
        extra_kwargs = {field: {"required": False} for field in OutcomeCommandSerializer.Meta.fields}
