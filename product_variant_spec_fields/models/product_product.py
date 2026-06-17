from odoo import fields, models


class ProductProduct(models.Model):
    _inherit = "product.product"

    display_product_name = fields.Char(string="Display Product Name")
    product_length = fields.Float(string="Length", digits=(16, 3))
    product_width = fields.Float(string="Width", digits=(16, 3))
    product_thickness = fields.Float(string="Thickness", digits=(16, 3))
    product_color = fields.Char(string="Color")

    def _get_product_specification_vals(self):
        self.ensure_one()
        product_fields = self._fields
        return {
            "display_product_name": self.display_product_name or False,
            "product_length": self.product_length or 0.0,
            "product_width": self.product_width or 0.0,
            "product_thickness": self.product_thickness or 0.0,
            "product_color": self.product_color or False,
            "hs_code": self.hs_code if "hs_code" in product_fields else False,
            "country_of_origin": (
                self.country_of_origin.id
                if "country_of_origin" in product_fields and self.country_of_origin
                else False
            ),
        }
