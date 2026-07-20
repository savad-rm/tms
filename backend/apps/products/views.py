from rest_framework import viewsets
from rest_framework.permissions import DjangoModelPermissions

from apps.audit.services import record_event

from .models import Manufacturer, Product, ProductCategory
from .serializers import ManufacturerSerializer, ProductCategorySerializer, ProductSerializer


class AuditModelViewSet(viewsets.ModelViewSet):
    permission_classes = [DjangoModelPermissions]

    def perform_create(self, serializer):
        entity = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        record_event(actor=self.request.user, action=f"{entity._meta.model_name}.created", entity=entity)

    def perform_update(self, serializer):
        entity = serializer.save(updated_by=self.request.user)
        record_event(actor=self.request.user, action=f"{entity._meta.model_name}.updated", entity=entity)


class ProductCategoryViewSet(AuditModelViewSet):
    queryset = ProductCategory.objects.all()
    serializer_class = ProductCategorySerializer
    search_fields = ["code", "name"]


class ManufacturerViewSet(AuditModelViewSet):
    queryset = Manufacturer.objects.all()
    serializer_class = ManufacturerSerializer
    search_fields = ["name", "country_code"]


class ProductViewSet(AuditModelViewSet):
    queryset = Product.objects.select_related("category", "manufacturer").exclude(
        status=Product.Status.ARCHIVED
    )
    serializer_class = ProductSerializer
    filterset_fields = ["status", "category", "manufacturer"]
    search_fields = ["sku", "name", "description"]
    ordering_fields = ["sku", "name", "status", "created_at"]
