from drf_spectacular.utils import extend_schema
from rest_framework import decorators, response, status, viewsets
from rest_framework.permissions import DjangoModelPermissions, IsAuthenticated

from apps.tenders.models import Tender

from .models import CustomerOrder, InvoiceEvidence, Shipment, SupplierOrder, TenderClosure
from .serializers import (
    ClosureCommandSerializer,
    CustomerOrderSerializer,
    FulfillmentStatusHistorySerializer,
    InvoiceEvidenceSerializer,
    InvoiceTransitionSerializer,
    ShipmentSerializer,
    ShipmentTransitionSerializer,
    SupplierOrderSerializer,
    SupplierOrderTransitionSerializer,
    TenderClosureSerializer,
)
from .services import (
    activate_customer_order,
    close_awarded_tender,
    complete_customer_order,
    transition_invoice,
    transition_shipment,
    transition_supplier_order,
)


class HistoryMixin:
    @decorators.action(detail=True, methods=["get"])
    def history(self, request, pk=None):
        entity = self.get_object()
        records = __import__(
            "apps.fulfillment.models", fromlist=["FulfillmentStatusHistory"]
        ).FulfillmentStatusHistory.objects.filter(entity_type=entity._meta.model_name, entity_id=entity.id)
        return response.Response(FulfillmentStatusHistorySerializer(records, many=True).data)


class CustomerOrderViewSet(HistoryMixin, viewsets.ModelViewSet):
    queryset = CustomerOrder.objects.select_related("tender", "evidence_document_version").prefetch_related(
        "lines"
    )
    serializer_class = CustomerOrderSerializer
    permission_classes = [DjangoModelPermissions]
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["tender", "status", "currency"]
    search_fields = ["number", "customer_po_number", "tender__number"]

    @decorators.action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def activate(self, request, pk=None):
        if not request.user.has_perm("fulfillment.activate_customer_order"):
            self.permission_denied(request, message="Customer order activation permission is required.")
        return response.Response(
            self.get_serializer(activate_customer_order(order=self.get_object(), actor=request.user)).data
        )

    @decorators.action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def complete(self, request, pk=None):
        if not request.user.has_perm("fulfillment.complete_customer_order"):
            self.permission_denied(request, message="Customer order completion permission is required.")
        return response.Response(
            self.get_serializer(complete_customer_order(order=self.get_object(), actor=request.user)).data
        )


class SupplierOrderViewSet(HistoryMixin, viewsets.ModelViewSet):
    queryset = SupplierOrder.objects.select_related("customer_order__tender", "supplier").prefetch_related(
        "lines__customer_order_line"
    )
    serializer_class = SupplierOrderSerializer
    permission_classes = [DjangoModelPermissions]
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["customer_order", "supplier", "status", "currency"]
    search_fields = ["number", "customer_order__number", "supplier__legal_name"]

    @extend_schema(request=SupplierOrderTransitionSerializer, responses={200: SupplierOrderSerializer})
    @decorators.action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def transition(self, request, pk=None):
        command = SupplierOrderTransitionSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        target = command.validated_data["target_status"]
        permissions = {
            SupplierOrder.Status.APPROVED: "fulfillment.approve_supplier_order",
            SupplierOrder.Status.ISSUED: "fulfillment.issue_supplier_order",
            SupplierOrder.Status.ACKNOWLEDGED: "fulfillment.acknowledge_supplier_order",
            SupplierOrder.Status.COMPLETED: "fulfillment.complete_supplier_order",
        }
        if not request.user.has_perm(permissions.get(target, "fulfillment.change_supplierorder")):
            self.permission_denied(request, message="Required supplier order permission is missing.")
        order = transition_supplier_order(
            order=self.get_object(), actor=request.user, **command.validated_data
        )
        return response.Response(self.get_serializer(order).data)


class ShipmentViewSet(HistoryMixin, viewsets.ModelViewSet):
    queryset = Shipment.objects.select_related("supplier_order__customer_order__tender").prefetch_related(
        "lines__supplier_order_line__customer_order_line"
    )
    serializer_class = ShipmentSerializer
    permission_classes = [DjangoModelPermissions]
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["supplier_order", "status", "carrier"]
    search_fields = ["number", "tracking_number", "container_number", "supplier_order__number"]

    @extend_schema(request=ShipmentTransitionSerializer, responses={200: ShipmentSerializer})
    @decorators.action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def transition(self, request, pk=None):
        command = ShipmentTransitionSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        target = command.validated_data["target_status"]
        permission = (
            "fulfillment.inspect_shipment"
            if target == Shipment.Status.INSPECTED
            else "fulfillment.transition_shipment"
        )
        if not request.user.has_perm(permission):
            self.permission_denied(request, message="Required shipment permission is missing.")
        shipment = transition_shipment(
            shipment=self.get_object(), actor=request.user, **command.validated_data
        )
        return response.Response(self.get_serializer(shipment).data)


class InvoiceEvidenceViewSet(viewsets.ModelViewSet):
    queryset = InvoiceEvidence.objects.select_related(
        "customer_order__tender", "invoice_document", "payment_document"
    )
    serializer_class = InvoiceEvidenceSerializer
    permission_classes = [DjangoModelPermissions]
    http_method_names = ["get", "post", "head", "options"]
    filterset_fields = ["customer_order", "status", "currency"]
    search_fields = ["external_invoice_number", "customer_order__number"]

    @extend_schema(request=InvoiceTransitionSerializer, responses={200: InvoiceEvidenceSerializer})
    @decorators.action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def transition(self, request, pk=None):
        command = InvoiceTransitionSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        target = command.validated_data["target_status"]
        permission = (
            "fulfillment.record_invoice_payment"
            if target == InvoiceEvidence.Status.PAID
            else "fulfillment.acknowledge_invoice"
        )
        if not request.user.has_perm(permission):
            self.permission_denied(request, message="Required invoice evidence permission is missing.")
        invoice = transition_invoice(invoice=self.get_object(), actor=request.user, **command.validated_data)
        return response.Response(self.get_serializer(invoice).data)


class TenderClosureViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TenderClosure.objects.select_related("tender", "closed_by")
    serializer_class = TenderClosureSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["tender"]

    @extend_schema(request=ClosureCommandSerializer, responses={201: TenderClosureSerializer})
    @decorators.action(
        detail=False,
        methods=["post"],
        url_path=r"tender/(?P<tender_id>[^/.]+)",
        permission_classes=[IsAuthenticated],
    )
    def close_tender(self, request, tender_id=None):
        if not request.user.has_perm("fulfillment.close_awarded_tender"):
            self.permission_denied(request, message="Awarded tender closure permission is required.")
        command = ClosureCommandSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        closure = close_awarded_tender(
            tender=Tender.objects.get(pk=tender_id), actor=request.user, **command.validated_data
        )
        return response.Response(self.get_serializer(closure).data, status=status.HTTP_201_CREATED)
