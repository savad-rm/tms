from django.contrib import admin

from .models import (
    CommercialProposal,
    CommercialProposalLine,
    ComplianceItem,
    ProposalGenerationJob,
    TechnicalProposal,
)

admin.site.register(
    [
        CommercialProposal,
        CommercialProposalLine,
        TechnicalProposal,
        ComplianceItem,
        ProposalGenerationJob,
    ]
)
