from django.db.models import Count
from drf_spectacular.utils import extend_schema
from rest_framework import decorators, response, viewsets
from rest_framework.permissions import DjangoModelPermissions

from apps.audit.services import record_event

from .models import Supplier, SupplierCertification, SupplierContact, SupplierProduct
from .serializers import (
    SupplierCertificationSerializer,
    SupplierContactSerializer,
    SupplierDetailSerializer,
    SupplierListSerializer,
    SupplierProductSerializer,
    SupplierStatusSerializer,
)
from .services import transition_supplier


class SupplierViewSet(viewsets.ModelViewSet):
    queryset = (
        Supplier.objects.prefetch_related("contacts", "product_links__product", "certifications")
        .annotate(product_count=Count("product_links"))
        .exclude(status=Supplier.Status.ARCHIVED)
    )
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["status", "country_code"]
    search_fields = ["code", "legal_name", "trading_name", "email", "registration_number"]
    ordering_fields = ["code", "legal_name", "status", "created_at"]

    def get_serializer_class(self):
        return SupplierListSerializer if self.action == "list" else SupplierDetailSerializer

    def perform_create(self, serializer):
        supplier = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        record_event(actor=self.request.user, action="supplier.created", entity=supplier)

    def perform_update(self, serializer):
        supplier = serializer.save(updated_by=self.request.user)
        record_event(actor=self.request.user, action="supplier.updated", entity=supplier)

    @extend_schema(request=SupplierStatusSerializer, responses={200: SupplierDetailSerializer})
    @decorators.action(detail=True, methods=["post"], url_path="transition")
    def transition(self, request, pk=None):
        command = SupplierStatusSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        supplier = transition_supplier(
            supplier=self.get_object(),
            actor=request.user,
            target_status=command.validated_data["target_status"],
            reason=command.validated_data.get("reason", ""),
        )
        return response.Response(SupplierDetailSerializer(supplier).data)


class SupplierChildViewSet(viewsets.ModelViewSet):
    permission_classes = [DjangoModelPermissions]

    def get_supplier(self):
        return Supplier.objects.get(pk=self.kwargs["supplier_pk"])

    def perform_create(self, serializer):
        entity = serializer.save(
            supplier=self.get_supplier(), created_by=self.request.user, updated_by=self.request.user
        )
        record_event(actor=self.request.user, action=f"{entity._meta.model_name}.created", entity=entity)

    def perform_update(self, serializer):
        entity = serializer.save(updated_by=self.request.user)
        record_event(actor=self.request.user, action=f"{entity._meta.model_name}.updated", entity=entity)


class SupplierContactViewSet(SupplierChildViewSet):
    queryset = SupplierContact.objects.none()
    serializer_class = SupplierContactSerializer

    def get_queryset(self):
        return SupplierContact.objects.filter(supplier_id=self.kwargs["supplier_pk"])


class SupplierProductViewSet(SupplierChildViewSet):
    queryset = SupplierProduct.objects.none()
    serializer_class = SupplierProductSerializer

    def get_queryset(self):
        return SupplierProduct.objects.select_related("product").filter(
            supplier_id=self.kwargs["supplier_pk"]
        )


class SupplierCertificationViewSet(SupplierChildViewSet):
    queryset = SupplierCertification.objects.none()
    serializer_class = SupplierCertificationSerializer

    def get_queryset(self):
        return SupplierCertification.objects.filter(supplier_id=self.kwargs["supplier_pk"])
