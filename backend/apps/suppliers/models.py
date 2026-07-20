from django.db import models

from apps.common.models import AuditedModel
from apps.products.models import Product


class Supplier(AuditedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_APPROVAL = "pending_approval", "Pending approval"
        APPROVED = "approved", "Approved"
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        ARCHIVED = "archived", "Archived"

    code = models.CharField(max_length=32, unique=True)
    legal_name = models.CharField(max_length=200)
    trading_name = models.CharField(max_length=200, blank=True)
    registration_number = models.CharField(max_length=100, blank=True)
    tax_identifier = models.CharField(max_length=100, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    website = models.URLField(blank=True)
    country_code = models.CharField(max_length=2, blank=True)
    address = models.TextField(blank=True)
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    qualification_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["legal_name"]
        permissions = [
            ("approve_supplier", "Can approve suppliers"),
            ("archive_supplier", "Can archive suppliers"),
        ]
        indexes = [models.Index(fields=["status", "legal_name"])]

    def __str__(self):
        return f"{self.code} - {self.legal_name}"


class SupplierContact(AuditedModel):
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="contacts")
    name = models.CharField(max_length=160)
    job_title = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-is_primary", "name"]

    def __str__(self):
        return f"{self.name} ({self.supplier.code})"


class SupplierProduct(AuditedModel):
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="product_links")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="supplier_links")
    supplier_product_code = models.CharField(max_length=80, blank=True)
    lead_time_days = models.PositiveIntegerField(null=True, blank=True)
    minimum_order_quantity = models.DecimalField(max_digits=18, decimal_places=4, null=True, blank=True)
    is_approved = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["product__name"]
        constraints = [models.UniqueConstraint(fields=["supplier", "product"], name="uniq_supplier_product")]

    def __str__(self):
        return f"{self.supplier.code} / {self.product.sku}"


class SupplierCertification(AuditedModel):
    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="certifications")
    name = models.CharField(max_length=160)
    reference_number = models.CharField(max_length=100, blank=True)
    issued_by = models.CharField(max_length=160, blank=True)
    issued_on = models.DateField(null=True, blank=True)
    expires_on = models.DateField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["expires_on", "name"]

    def __str__(self):
        return f"{self.supplier.code} - {self.name}"
