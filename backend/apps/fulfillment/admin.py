from django.contrib import admin

from .models import (
    CustomerOrder,
    CustomerOrderLine,
    FulfillmentStatusHistory,
    InvoiceEvidence,
    Shipment,
    ShipmentLine,
    SupplierOrder,
    SupplierOrderLine,
    TenderClosure,
)

admin.site.register(
    [
        CustomerOrder,
        CustomerOrderLine,
        SupplierOrder,
        SupplierOrderLine,
        Shipment,
        ShipmentLine,
        FulfillmentStatusHistory,
        InvoiceEvidence,
        TenderClosure,
    ]
)
