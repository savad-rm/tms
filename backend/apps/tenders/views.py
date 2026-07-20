from django.db.models import Count
from drf_spectacular.utils import extend_schema
from rest_framework import decorators, response, viewsets
from rest_framework.permissions import DjangoModelPermissions, IsAuthenticated

from .models import Tender
from .serializers import (
    OutcomeCommandSerializer,
    OutcomeCorrectionSerializer,
    SubmissionCommandSerializer,
    TenderDetailSerializer,
    TenderListSerializer,
    TenderOutcomeSerializer,
    TenderStatusHistorySerializer,
    TenderSubmissionSerializer,
    TransitionSerializer,
)
from .services import correct_outcome, record_outcome, submit_tender, transition_tender


class TenderViewSet(viewsets.ModelViewSet):
    queryset = (
        Tender.objects.select_related("customer", "owner")
        .prefetch_related("items", "team__user")
        .annotate(item_count=Count("items"))
        .exclude(status=Tender.Status.ARCHIVED)
    )
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["status", "customer", "owner", "department", "category"]
    search_fields = ["number", "title", "customer__legal_name", "description"]
    ordering_fields = ["number", "title", "submission_deadline", "status", "created_at"]

    def get_serializer_class(self):
        return TenderListSerializer if self.action == "list" else TenderDetailSerializer

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

    @extend_schema(request=TransitionSerializer, responses={200: TenderDetailSerializer})
    @decorators.action(
        detail=True, methods=["post"], url_path="transition", permission_classes=[IsAuthenticated]
    )
    def transition(self, request, pk=None):
        self.check_object_permissions(request, self.get_object())
        if not request.user.has_perm("tenders.transition_tender"):
            self.permission_denied(request, message="Tender transition permission is required.")
        command = TransitionSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        tender = transition_tender(
            tender=self.get_object(),
            actor=request.user,
            target_status=command.validated_data["target_status"],
            reason=command.validated_data.get("reason", ""),
        )
        return response.Response(TenderDetailSerializer(tender, context={"request": request}).data)

    @decorators.action(detail=True, methods=["get"], url_path="history")
    def history(self, request, pk=None):
        tender = self.get_object()
        return response.Response(TenderStatusHistorySerializer(tender.status_history.all(), many=True).data)

    @extend_schema(request=SubmissionCommandSerializer, responses={201: TenderSubmissionSerializer})
    @decorators.action(
        detail=True, methods=["post"], url_path="submit-package", permission_classes=[IsAuthenticated]
    )
    def submit_package(self, request, pk=None):
        if not request.user.has_perm("tenders.submit_tender"):
            self.permission_denied(request, message="Tender submission permission is required.")
        command = SubmissionCommandSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        submission = submit_tender(tender=self.get_object(), actor=request.user, **command.validated_data)
        return response.Response(TenderSubmissionSerializer(submission).data, status=201)

    @extend_schema(request=None, responses={200: TenderDetailSerializer})
    @decorators.action(
        detail=True,
        methods=["post"],
        url_path="start-client-evaluation",
        permission_classes=[IsAuthenticated],
    )
    def start_client_evaluation(self, request, pk=None):
        if not request.user.has_perm("tenders.transition_tender"):
            self.permission_denied(request, message="Tender transition permission is required.")
        tender = transition_tender(
            tender=self.get_object(),
            actor=request.user,
            target_status=Tender.Status.CLIENT_EVALUATION,
            reason="Client evaluation started",
        )
        return response.Response(TenderDetailSerializer(tender, context={"request": request}).data)

    @extend_schema(request=OutcomeCommandSerializer, responses={201: TenderOutcomeSerializer})
    @decorators.action(
        detail=True, methods=["post"], url_path="record-outcome", permission_classes=[IsAuthenticated]
    )
    def record_outcome(self, request, pk=None):
        if not request.user.has_perm("tenders.record_tender_outcome"):
            self.permission_denied(request, message="Tender outcome permission is required.")
        command = OutcomeCommandSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        outcome = record_outcome(tender=self.get_object(), actor=request.user, **command.validated_data)
        return response.Response(TenderOutcomeSerializer(outcome).data, status=201)

    @decorators.action(detail=True, methods=["get"])
    def submissions(self, request, pk=None):
        return response.Response(
            TenderSubmissionSerializer(self.get_object().submissions.all(), many=True).data
        )

    @decorators.action(detail=True, methods=["get"])
    def outcome(self, request, pk=None):
        tender = self.get_object()
        if not hasattr(tender, "outcome"):
            return response.Response(status=404)
        return response.Response(TenderOutcomeSerializer(tender.outcome).data)

    @extend_schema(request=OutcomeCorrectionSerializer, responses={200: TenderOutcomeSerializer})
    @decorators.action(
        detail=True, methods=["patch"], url_path="correct-outcome", permission_classes=[IsAuthenticated]
    )
    def correct_outcome_action(self, request, pk=None):
        if not request.user.has_perm("tenders.correct_tender_outcome"):
            self.permission_denied(request, message="Tender outcome correction permission is required.")
        command = OutcomeCorrectionSerializer(data=request.data, partial=True)
        command.is_valid(raise_exception=True)
        data = dict(command.validated_data)
        reason = data.pop("reason", "")
        outcome = correct_outcome(
            outcome=self.get_object().outcome, actor=request.user, reason=reason, **data
        )
        return response.Response(TenderOutcomeSerializer(outcome).data)
