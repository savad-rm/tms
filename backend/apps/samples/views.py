from drf_spectacular.utils import extend_schema
from rest_framework import decorators, response, viewsets
from rest_framework.permissions import DjangoModelPermissions, IsAuthenticated

from .models import SampleRequest
from .serializers import SampleRequestSerializer, SampleStatusHistorySerializer, SampleTransitionSerializer
from .services import transition_sample


class SampleRequestViewSet(viewsets.ModelViewSet):
    queryset = SampleRequest.objects.select_related("tender", "tender_item__product", "assigned_to")
    serializer_class = SampleRequestSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["tender", "tender_item", "status", "assigned_to", "return_required"]
    search_fields = ["tender__number", "purpose", "tracking_number", "dispatch_reference"]
    ordering_fields = ["created_at", "required_by", "status"]

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

    @extend_schema(request=SampleTransitionSerializer, responses={200: SampleRequestSerializer})
    @decorators.action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def transition(self, request, pk=None):
        sample = self.get_object()
        command = SampleTransitionSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        target = command.validated_data["target_status"]
        permission = (
            "samples.evaluate_sample"
            if target == SampleRequest.Status.EVALUATED
            else (
                "samples.approve_sample"
                if target == SampleRequest.Status.APPROVED
                else "samples.transition_sample"
            )
        )
        if not request.user.has_perm(permission):
            self.permission_denied(request, message="The required sample workflow permission is missing.")
        sample = transition_sample(sample=sample, actor=request.user, **command.validated_data)
        return response.Response(self.get_serializer(sample).data)

    @decorators.action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        return response.Response(
            SampleStatusHistorySerializer(self.get_object().status_history.all(), many=True).data
        )
