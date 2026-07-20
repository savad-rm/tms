from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import decorators, response, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import DjangoModelPermissions

from apps.audit.services import record_event

from .models import ApprovalInstance, ApprovalStepInstance, ApprovalWorkflow
from .serializers import ApprovalInstanceSerializer, WorkflowSerializer
from .services import publish_workflow


class WorkflowViewSet(viewsets.ModelViewSet):
    queryset = ApprovalWorkflow.objects.prefetch_related("steps__assignee_group", "steps__assignee_user")
    serializer_class = WorkflowSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["code", "entity_type", "is_active"]
    search_fields = ["code", "name", "description"]
    ordering_fields = ["code", "version", "created_at"]

    def perform_update(self, serializer):
        if serializer.instance.is_active:
            raise ValidationError({"workflow": "Published workflow versions are immutable."})
        workflow = serializer.save(updated_by=self.request.user)
        record_event(actor=self.request.user, action="approval.workflow_updated", entity=workflow)

    def destroy(self, request, *args, **kwargs):
        if self.get_object().is_active:
            raise ValidationError({"workflow": "Published workflow versions cannot be deleted."})
        return super().destroy(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: WorkflowSerializer})
    @decorators.action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        if not request.user.has_perm("approvals.publish_workflow"):
            raise PermissionDenied("Workflow publish permission is required.")
        workflow = publish_workflow(workflow=self.get_object(), actor=request.user)
        return response.Response(WorkflowSerializer(workflow).data)


class ApprovalInstanceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ApprovalInstance.objects.select_related("workflow", "requested_by").prefetch_related(
        "steps__assigned_group", "steps__assigned_user", "steps__decided_by"
    )
    serializer_class = ApprovalInstanceSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["entity_type", "status", "requested_by"]
    search_fields = ["title_snapshot"]
    ordering_fields = ["requested_at", "completed_at", "status"]

    @decorators.action(detail=False, methods=["get"], url_path="my-inbox")
    def inbox(self, request):
        if request.user.is_superuser:
            queryset = self.get_queryset().filter(
                status=ApprovalInstance.Status.IN_PROGRESS,
                steps__status=ApprovalStepInstance.Status.ACTIVE,
            )
        else:
            group_ids = request.user.groups.values_list("id", flat=True)
            permission_names = request.user.get_all_permissions()
            queryset = (
                self.get_queryset()
                .filter(
                    status=ApprovalInstance.Status.IN_PROGRESS,
                    steps__status=ApprovalStepInstance.Status.ACTIVE,
                )
                .filter(
                    Q(steps__assigned_user=request.user)
                    | Q(steps__assigned_group_id__in=group_ids)
                    | Q(steps__required_permission__in=permission_names)
                )
            )
        page = self.paginate_queryset(queryset.distinct())
        serializer = self.get_serializer(page, many=True)
        return self.get_paginated_response(serializer.data)
