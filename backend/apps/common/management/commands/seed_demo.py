from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.approvals.models import ApprovalWorkflow, ApprovalWorkflowStep
from apps.approvals.services import publish_workflow
from apps.customers.models import Customer
from apps.identity.models import User
from apps.products.models import Product, ProductCategory
from apps.rfqs.models import Rfq
from apps.rfqs.services import create_rfq
from apps.suppliers.models import Supplier
from apps.tenders.models import Tender, TenderItem
from apps.tenders.services import create_tender, transition_tender


class Command(BaseCommand):
    help = "Create local demonstration data (development only)."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data can only be seeded with DEBUG enabled.")

        user, _ = User.objects.get_or_create(
            email="admin@tms.local",
            defaults={
                "display_name": "Amina Rahman",
                "department": "Tender Operations",
                "job_title": "Tender Manager",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        user.set_password("ChangeMe123!")
        user.save()

        group, _ = Group.objects.get_or_create(name="Tender Managers")
        group.permissions.set(
            Permission.objects.filter(
                content_type__app_label__in=[
                    "tenders",
                    "customers",
                    "products",
                    "suppliers",
                    "rfqs",
                ]
            )
        )
        user.groups.add(group)

        for code, name, entity_type in [
            (
                "demo-commercial",
                "Demo commercial approval",
                ApprovalWorkflow.EntityType.COMMERCIAL_PROPOSAL,
            ),
            (
                "demo-technical",
                "Demo technical approval",
                ApprovalWorkflow.EntityType.TECHNICAL_PROPOSAL,
            ),
        ]:
            workflow, _ = ApprovalWorkflow.objects.get_or_create(
                code=code,
                version=1,
                defaults={
                    "name": name,
                    "entity_type": entity_type,
                    "allow_self_approval": True,
                    "description": "Development-only streamlined workflow",
                    "created_by": user,
                    "updated_by": user,
                },
            )
            if not workflow.steps.exists():
                ApprovalWorkflowStep.objects.create(
                    workflow=workflow,
                    sequence=1,
                    name="Tender manager review",
                    assignee_user=user,
                    sla_hours=24,
                )
            if not workflow.is_active:
                publish_workflow(workflow=workflow, actor=user)

        customer, _ = Customer.objects.get_or_create(
            code="CUS-001",
            defaults={"legal_name": "Central City Medical Authority", "status": Customer.Status.ACTIVE},
        )
        if not Tender.objects.exists():
            for offset, title in [
                (4, "ICU patient monitoring systems"),
                (9, "Laboratory diagnostic reagents"),
                (16, "Surgical theatre equipment supply"),
            ]:
                create_tender(
                    actor=user,
                    validated_data={
                        "title": title,
                        "customer": customer,
                        "source": "portal",
                        "department": "Tender Operations",
                        "category": "Medical equipment",
                        "submission_deadline": timezone.now() + timedelta(days=offset),
                        "owner": user,
                    },
                )

        product_category, _ = ProductCategory.objects.get_or_create(
            code="MON", defaults={"name": "Patient monitoring"}
        )
        product, _ = Product.objects.get_or_create(
            sku="MON-100",
            defaults={
                "name": "Multiparameter patient monitor",
                "category": product_category,
                "unit_of_measure": "each",
                "status": Product.Status.ACTIVE,
            },
        )
        suppliers = []
        for code, name, country in [
            ("SUP-001", "MedTech Instruments", "DE"),
            ("SUP-002", "Clinical Systems Trading", "AE"),
        ]:
            supplier, _ = Supplier.objects.get_or_create(
                code=code,
                defaults={
                    "legal_name": name,
                    "country_code": country,
                    "email": f"sales@{code.lower()}.example",
                    "status": Supplier.Status.ACTIVE,
                },
            )
            suppliers.append(supplier)

        sourcing_tender = Tender.objects.filter(title="Regional hospital monitor procurement").first()
        if sourcing_tender is None:
            sourcing_tender = create_tender(
                actor=user,
                validated_data={
                    "title": "Regional hospital monitor procurement",
                    "customer": customer,
                    "source": "portal",
                    "department": "Tender Operations",
                    "category": "Medical equipment",
                    "submission_deadline": timezone.now() + timedelta(days=24),
                    "owner": user,
                },
            )
            transition_tender(
                tender=sourcing_tender,
                actor=user,
                target_status=Tender.Status.OPEN,
                reason="Demo qualification complete",
            )
            sourcing_tender = transition_tender(
                tender=sourcing_tender,
                actor=user,
                target_status=Tender.Status.RFQ_PREPARATION,
                reason="Demo sourcing preparation",
            )
        tender_item, _ = TenderItem.objects.get_or_create(
            tender=sourcing_tender,
            line_number=1,
            defaults={
                "product": product,
                "description": "Multiparameter patient monitor with central station connectivity",
                "specification": "ECG, SpO2, NIBP, temperature and respiration",
                "quantity": 24,
                "unit_of_measure": "each",
                "status": TenderItem.Status.APPROVED,
                "created_by": user,
                "updated_by": user,
            },
        )
        if (
            sourcing_tender.status == Tender.Status.RFQ_PREPARATION
            and not Rfq.objects.filter(tender=sourcing_tender).exists()
        ):
            create_rfq(
                actor=user,
                data={
                    "tender": sourcing_tender,
                    "title": "Patient monitoring equipment RFQ",
                    "response_deadline": timezone.now() + timedelta(days=8),
                    "requested_delivery_date": timezone.localdate() + timedelta(days=75),
                    "delivery_location": "Central warehouse",
                },
                item_data=[{"tender_item": tender_item, "requested_quantity": 24}],
                suppliers=suppliers,
            )
        self.stdout.write(self.style.SUCCESS("Demo ready: admin@tms.local / ChangeMe123!"))
