from odoo import fields, models


class ProductProduct(models.Model):
    _inherit = "product.product"

    variant_invoice_product_name = fields.Char(string="Document Product Name")
    variant_dimension_length = fields.Float(string="Length", digits=(16, 3))
    variant_dimension_width = fields.Float(string="Width", digits=(16, 3))
    variant_dimension_thickness = fields.Float(string="Thickness", digits=(16, 3))

    def _get_document_product_name(self):
        self.ensure_one()
        return (
            self.variant_invoice_product_name
            or self.invoice_product_name
            or self.display_name
        )

    def _get_configured_document_product_name(self):
        self.ensure_one()
        return self.variant_invoice_product_name or self.invoice_product_name or False
