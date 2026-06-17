from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    invoice_product_name = fields.Char(string="Document Product Name")
    dimension_length = fields.Float(string="Length", digits=(16, 3))
    dimension_width = fields.Float(string="Width", digits=(16, 3))
    dimension_thickness = fields.Float(string="Thickness", digits=(16, 3))
