from django.contrib import admin

from .models import (
    ApprovalDecision,
    ApprovalInstance,
    ApprovalStepInstance,
    ApprovalWorkflow,
    ApprovalWorkflowStep,
)

admin.site.register(
    [ApprovalWorkflow, ApprovalWorkflowStep, ApprovalInstance, ApprovalStepInstance, ApprovalDecision]
)
