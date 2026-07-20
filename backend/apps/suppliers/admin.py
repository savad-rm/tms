from django.contrib import admin

from .models import Supplier, SupplierCertification, SupplierContact, SupplierProduct

admin.site.register([Supplier, SupplierContact, SupplierProduct, SupplierCertification])
