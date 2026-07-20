from drf_spectacular.utils import extend_schema
from rest_framework import decorators, response, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import DjangoModelPermissions, IsAuthenticated

from apps.audit.services import record_event

from .models import CommercialProposal, ProposalGenerationJob, TechnicalProposal
from .serializers import (
    ApprovalRequestSerializer,
    CommercialProposalSerializer,
    GenerationJobSerializer,
    ProposalDecisionSerializer,
    TechnicalProposalSerializer,
)
from .services import decide_proposal, lock_proposal, submit_proposal_for_approval


class ProposalViewSetMixin:
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["tender", "status"]
    search_fields = ["tender__number", "tender__title", "revision_reason"]
    ordering_fields = ["tender__number", "version", "created_at", "updated_at"]
    proposal_type = None

    def perform_update(self, serializer):
        proposal = serializer.save()
        record_event(
            actor=self.request.user, action=f"{self.proposal_type}_proposal.updated", entity=proposal
        )

    def destroy(self, request, *args, **kwargs):
        if self.get_object().status != self.get_object().Status.DRAFT:
            raise ValidationError({"status": "Only draft proposal versions can be deleted."})
        record_event(
            actor=request.user,
            action=f"{self.proposal_type}_proposal.draft_deleted",
            entity=self.get_object(),
        )
        return super().destroy(request, *args, **kwargs)

    @extend_schema(request=ApprovalRequestSerializer)
    @decorators.action(
        detail=True,
        methods=["post"],
        url_path="request-approval",
        permission_classes=[IsAuthenticated],
    )
    def request_approval(self, request, pk=None):
        model_name = self.get_queryset().model._meta.model_name
        if not request.user.has_perm(f"proposals.change_{model_name}"):
            self.permission_denied(request, message="Proposal change permission is required.")
        command = ApprovalRequestSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        proposal = submit_proposal_for_approval(
            proposal=self.get_object(),
            proposal_type=self.proposal_type,
            workflow=command.validated_data["workflow"],
            actor=request.user,
        )
        return response.Response(self.get_serializer(proposal).data)

    @extend_schema(request=ProposalDecisionSerializer)
    @decorators.action(
        detail=True,
        methods=["post"],
        url_path="decide-approval",
        permission_classes=[IsAuthenticated],
    )
    def decide(self, request, pk=None):
        command = ProposalDecisionSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        proposal = decide_proposal(proposal=self.get_object(), actor=request.user, **command.validated_data)
        return response.Response(self.get_serializer(proposal).data)

    @extend_schema(request=None)
    @decorators.action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def lock(self, request, pk=None):
        proposal = lock_proposal(proposal=self.get_object(), actor=request.user)
        return response.Response(self.get_serializer(proposal).data)

    @extend_schema(request=None, responses={201: GenerationJobSerializer})
    @decorators.action(
        detail=True,
        methods=["post"],
        url_path="generation-jobs",
        permission_classes=[IsAuthenticated],
    )
    def generate(self, request, pk=None):
        proposal = self.get_object()
        model_name = self.get_queryset().model._meta.model_name
        if not request.user.has_perm(f"proposals.change_{model_name}"):
            self.permission_denied(request, message="Proposal generation permission is required.")
        if proposal.status not in {proposal.Status.APPROVED, proposal.Status.LOCKED}:
            raise ValidationError({"status": "Only approved or locked proposals can be generated."})
        job = ProposalGenerationJob.objects.create(
            proposal_type=self.proposal_type,
            proposal_id=proposal.id,
            created_by=request.user,
            updated_by=request.user,
            manifest={
                "proposalVersion": proposal.version,
                "tenderId": str(proposal.tender_id),
                "state": "awaiting_renderer",
            },
        )
        record_event(actor=request.user, action="proposal.generation_queued", entity=job)
        return response.Response(GenerationJobSerializer(job).data, status=201)


class CommercialProposalViewSet(ProposalViewSetMixin, viewsets.ModelViewSet):
    queryset = CommercialProposal.objects.select_related("tender", "source_rfq", "approval").prefetch_related(
        "lines__tender_item", "lines__source_quotation_line", "approval__steps"
    )
    serializer_class = CommercialProposalSerializer
    proposal_type = ProposalGenerationJob.ProposalType.COMMERCIAL


class TechnicalProposalViewSet(ProposalViewSetMixin, viewsets.ModelViewSet):
    queryset = TechnicalProposal.objects.select_related("tender", "approval").prefetch_related(
        "compliance_items__tender_item", "approval__steps"
    )
    serializer_class = TechnicalProposalSerializer
    proposal_type = ProposalGenerationJob.ProposalType.TECHNICAL


class GenerationJobViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ProposalGenerationJob.objects.all()
    serializer_class = GenerationJobSerializer
    permission_classes = [DjangoModelPermissions]
    filterset_fields = ["proposal_type", "proposal_id", "status"]
    ordering_fields = ["created_at", "completed_at", "status"]
