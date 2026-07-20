from rest_framework import serializers

from .models import SampleRequest, SampleStatusHistory
from .services import create_sample


class SampleRequestSerializer(serializers.ModelSerializer):
    tender_number = serializers.CharField(source="tender.number", read_only=True)
    product_name = serializers.CharField(source="tender_item.product.name", read_only=True, default="")

    class Meta:
        model = SampleRequest
        fields = "__all__"
        read_only_fields = [
            "id",
            "status",
            "unit_of_measure_snapshot",
            "dispatched_at",
            "delivered_at",
            "returned_at",
            "evaluation_result",
            "evaluation_notes",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]

    def create(self, validated_data):
        return create_sample(actor=self.context["request"].user, validated_data=validated_data)


class SampleTransitionSerializer(serializers.Serializer):
    target_status = serializers.ChoiceField(choices=SampleRequest.Status.choices)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    evaluation_result = serializers.ChoiceField(
        choices=SampleRequest.EvaluationResult.choices, required=False, allow_blank=True
    )
    evaluation_notes = serializers.CharField(required=False, allow_blank=True)


class SampleStatusHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.display_name", read_only=True)

    class Meta:
        model = SampleStatusHistory
        fields = "__all__"
