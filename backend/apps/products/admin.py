from django.contrib import admin

from .models import Manufacturer, Product, ProductCategory

admin.site.register([ProductCategory, Manufacturer, Product])
