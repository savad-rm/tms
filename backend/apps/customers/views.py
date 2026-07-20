from rest_framework import viewsets
from rest_framework.permissions import DjangoModelPermissions

from apps.audit.services import record_event

from .models import Customer
from .serializers import CustomerSerializer


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.exclude(status=Customer.Status.ARCHIVED)
    serializer_class = CustomerSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["status"]
    search_fields = ["code", "legal_name", "trading_name", "email"]
    ordering_fields = ["code", "legal_name", "status", "created_at"]

    def perform_create(self, serializer):
        customer = serializer.save(created_by=self.request.user, updated_by=self.request.user)
        record_event(actor=self.request.user, action="customer.created", entity=customer)

    def perform_update(self, serializer):
        before = {"status": serializer.instance.status, "legalName": serializer.instance.legal_name}
        customer = serializer.save(updated_by=self.request.user)
        record_event(
            actor=self.request.user,
            action="customer.updated",
            entity=customer,
            changes={
                "before": before,
                "after": {"status": customer.status, "legalName": customer.legal_name},
            },
        )
