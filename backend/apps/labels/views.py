from drf_spectacular.utils import extend_schema
from rest_framework import decorators, response, viewsets
from rest_framework.permissions import DjangoModelPermissions, IsAuthenticated

from .models import LabelPrintJob, LabelTemplate
from .serializers import LabelPrintJobSerializer, LabelTemplateSerializer
from .services import publish_template


class LabelTemplateViewSet(viewsets.ModelViewSet):
    queryset = LabelTemplate.objects.all()
    serializer_class = LabelTemplateSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["code", "label_type", "status"]
    search_fields = ["code", "name"]

    def perform_update(self, serializer):
        if self.get_object().status != LabelTemplate.Status.DRAFT:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"status": "Published or retired templates are immutable."})
        serializer.save(updated_by=self.request.user)

    @extend_schema(request=None, responses={200: LabelTemplateSerializer})
    @decorators.action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def publish(self, request, pk=None):
        if not request.user.has_perm("labels.publish_label_template"):
            self.permission_denied(request, message="Label publishing permission is required.")
        return response.Response(
            self.get_serializer(publish_template(template=self.get_object(), actor=request.user)).data
        )


class LabelPrintJobViewSet(viewsets.ModelViewSet):
    queryset = LabelPrintJob.objects.select_related("template", "reprint_of")
    serializer_class = LabelPrintJobSerializer
    permission_classes = [DjangoModelPermissions]
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["template", "status", "source_type", "source_id"]

    def perform_create(self, serializer):
        reprint = serializer.validated_data.get("reprint_of")
        permission = "labels.reprint_label" if reprint else "labels.print_label"
        if not self.request.user.has_perm(permission):
            self.permission_denied(self.request, message="The required label print permission is missing.")
        serializer.save()
