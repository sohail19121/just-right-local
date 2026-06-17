from odoo import models


class ReportProductDimensionInvoice(models.AbstractModel):
    _name = 'report.product_dimension_invoice_pdf.inv_pdf'
    _description = 'Product Dimension Invoice Report'
    _inherit = 'report.account.report_invoice'


class ReportProductDimensionInvoiceWithPayments(models.AbstractModel):
    _name = 'report.product_dimension_invoice_pdf.inv_pdf_pay'
    _description = 'Product Dimension Invoice Report With Payments'
    _inherit = 'report.account.report_invoice_with_payments'
