from django.contrib import admin

from .models import (
    Quotation,
    QuotationLine,
    Rfq,
    RfqInvitation,
    RfqItem,
    RfqSequence,
    RfqStatusHistory,
    SupplierSelection,
)

admin.site.register(
    [
        RfqSequence,
        Rfq,
        RfqItem,
        RfqInvitation,
        Quotation,
        QuotationLine,
        SupplierSelection,
        RfqStatusHistory,
    ]
)
