from rest_framework import serializers

from .models import Supplier, SupplierCertification, SupplierContact, SupplierProduct


class SupplierContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = SupplierContact
        fields = ["id", "name", "job_title", "email", "phone", "is_primary", "is_active"]
        read_only_fields = ["id"]


class SupplierProductSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_sku = serializers.CharField(source="product.sku", read_only=True)

    class Meta:
        model = SupplierProduct
        fields = [
            "id",
            "product",
            "product_name",
            "product_sku",
            "supplier_product_code",
            "lead_time_days",
            "minimum_order_quantity",
            "is_approved",
            "notes",
        ]
        read_only_fields = ["id"]


class SupplierCertificationSerializer(serializers.ModelSerializer):
    is_expired = serializers.SerializerMethodField()

    class Meta:
        model = SupplierCertification
        fields = [
            "id",
            "name",
            "reference_number",
            "issued_by",
            "issued_on",
            "expires_on",
            "is_verified",
            "is_expired",
            "notes",
        ]
        read_only_fields = ["id", "is_expired"]

    def get_is_expired(self, obj) -> bool:
        from django.utils import timezone

        return bool(obj.expires_on and obj.expires_on < timezone.localdate())


class SupplierListSerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True)
    primary_contact = serializers.SerializerMethodField()

    class Meta:
        model = Supplier
        fields = [
            "id",
            "code",
            "legal_name",
            "trading_name",
            "email",
            "phone",
            "country_code",
            "status",
            "product_count",
            "primary_contact",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "product_count", "primary_contact", "created_at", "updated_at"]

    def get_primary_contact(self, obj) -> dict | None:
        contact = next((item for item in obj.contacts.all() if item.is_primary and item.is_active), None)
        return SupplierContactSerializer(contact).data if contact else None


class SupplierDetailSerializer(SupplierListSerializer):
    contacts = SupplierContactSerializer(many=True, read_only=True)
    products = SupplierProductSerializer(source="product_links", many=True, read_only=True)
    certifications = SupplierCertificationSerializer(many=True, read_only=True)

    class Meta(SupplierListSerializer.Meta):
        fields = SupplierListSerializer.Meta.fields + [
            "registration_number",
            "tax_identifier",
            "website",
            "address",
            "qualification_notes",
            "contacts",
            "products",
            "certifications",
        ]


class SupplierStatusSerializer(serializers.Serializer):
    target_status = serializers.ChoiceField(choices=Supplier.Status.choices)
    reason = serializers.CharField(required=False, allow_blank=True, max_length=2000)
