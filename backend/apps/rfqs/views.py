from django.db.models import Count, Q
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import decorators, response, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import DjangoModelPermissions

from apps.audit.services import record_event

from .models import Quotation, Rfq
from .serializers import (
    QuotationDetailSerializer,
    QuotationListSerializer,
    RfqDetailSerializer,
    RfqListSerializer,
    SupplierSelectionCommandSerializer,
    SupplierSelectionSerializer,
)
from .services import issue_rfq, select_supplier, submit_quotation


class RfqViewSet(viewsets.ModelViewSet):
    queryset = (
        Rfq.objects.select_related("tender")
        .prefetch_related(
            "items__tender_item__product",
            "invitations__supplier",
            "quotations__supplier",
            "status_history",
        )
        .annotate(
            supplier_count=Count("invitations", distinct=True),
            response_count=Count(
                "quotations",
                filter=Q(quotations__status__in=[Quotation.Status.SUBMITTED, Quotation.Status.SELECTED]),
                distinct=True,
            ),
        )
        .exclude(status=Rfq.Status.ARCHIVED)
    )
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["status", "tender"]
    search_fields = ["number", "title", "tender__number", "tender__title"]
    ordering_fields = ["number", "title", "response_deadline", "status", "created_at"]

    def get_serializer_class(self):
        return RfqListSerializer if self.action == "list" else RfqDetailSerializer

    def perform_update(self, serializer):
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        rfq = self.get_object()
        if rfq.status != Rfq.Status.DRAFT:
            raise ValidationError({"status": "Issued RFQs cannot be deleted."})
        record_event(actor=request.user, action="rfq.draft_deleted", entity=rfq)
        return super().destroy(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: RfqDetailSerializer})
    @decorators.action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        if not request.user.has_perm("rfqs.issue_rfq"):
            self.permission_denied(request, message="RFQ issue permission is required.")
        rfq = issue_rfq(rfq=self.get_object(), actor=request.user)
        return response.Response(RfqDetailSerializer(rfq).data)

    @extend_schema(
        request=SupplierSelectionCommandSerializer,
        responses={200: SupplierSelectionSerializer},
    )
    @decorators.action(detail=True, methods=["post"], url_path="select-supplier")
    def select(self, request, pk=None):
        if not request.user.has_perm("rfqs.select_supplier"):
            self.permission_denied(request, message="Supplier selection permission is required.")
        command = SupplierSelectionCommandSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        selection = select_supplier(
            rfq=self.get_object(),
            quotation=command.validated_data["quotation"],
            actor=request.user,
            rationale=command.validated_data["rationale"],
        )
        return response.Response(SupplierSelectionSerializer(selection).data)

    @extend_schema(responses={200: OpenApiResponse(description="Line-by-line quotation comparison matrix.")})
    @decorators.action(detail=True, methods=["get"])
    def comparison(self, request, pk=None):
        rfq = self.get_object()
        quotations = list(
            rfq.quotations.filter(status__in=[Quotation.Status.SUBMITTED, Quotation.Status.SELECTED])
            .select_related("supplier")
            .prefetch_related("lines__rfq_item__tender_item")
            .order_by("supplier__legal_name", "-revision")
        )
        latest = {}
        for quotation in quotations:
            latest.setdefault(quotation.supplier_id, quotation)
        selected_quotes = list(latest.values())
        currencies = sorted({quote.currency for quote in selected_quotes})
        rows = []
        for item in rfq.items.select_related("tender_item").all():
            offers = []
            for quotation in selected_quotes:
                line = next((line for line in quotation.lines.all() if line.rfq_item_id == item.id), None)
                offers.append(
                    {
                        "quotation_id": str(quotation.id),
                        "supplier_id": str(quotation.supplier_id),
                        "supplier_name": quotation.supplier.legal_name,
                        "revision": quotation.revision,
                        "currency": quotation.currency,
                        "unit_price": str(line.unit_price) if line and line.unit_price is not None else None,
                        "line_total": str(line.line_total) if line else None,
                        "lead_time_days": line.lead_time_days if line else None,
                        "is_compliant": line.is_compliant if line else None,
                        "deviation": line.deviation if line else "",
                        "no_quote_reason": line.no_quote_reason if line else "No response for this item",
                    }
                )
            rows.append(
                {
                    "rfq_item_id": str(item.id),
                    "tender_line_number": item.tender_item.line_number,
                    "description": item.tender_item.description,
                    "requested_quantity": str(item.requested_quantity),
                    "unit_of_measure": item.tender_item.unit_of_measure,
                    "offers": offers,
                }
            )
        return response.Response(
            {
                "rfq_id": str(rfq.id),
                "rfq_number": rfq.number,
                "currencies": currencies,
                "currency_comparable": len(currencies) <= 1,
                "currency_note": "Configure an approved FX policy before cross-currency ranking."
                if len(currencies) > 1
                else "All current offers use one currency.",
                "rows": rows,
            }
        )


class QuotationViewSet(viewsets.ModelViewSet):
    queryset = Quotation.objects.select_related("rfq", "supplier").prefetch_related(
        "lines__rfq_item__tender_item"
    )
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["rfq", "supplier", "status", "currency"]
    search_fields = ["rfq__number", "supplier__legal_name", "supplier_reference"]
    ordering_fields = ["quotation_date", "revision", "submitted_at", "created_at"]

    def get_serializer_class(self):
        return QuotationListSerializer if self.action == "list" else QuotationDetailSerializer

    def perform_update(self, serializer):
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        quotation = self.get_object()
        if quotation.status != Quotation.Status.DRAFT:
            raise ValidationError({"status": "Submitted quotation revisions cannot be deleted."})
        record_event(actor=request.user, action="quotation.draft_deleted", entity=quotation)
        return super().destroy(request, *args, **kwargs)

    @extend_schema(request=None, responses={200: QuotationDetailSerializer})
    @decorators.action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        quotation = submit_quotation(quotation=self.get_object(), actor=request.user)
        return response.Response(QuotationDetailSerializer(quotation).data, status=status.HTTP_200_OK)
