from odoo import models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def _get_matrix(self, product_template):
        matrix = super()._get_matrix(product_template)

        variants_by_combination = {
            tuple(sorted(variant.product_template_attribute_value_ids.ids)): variant
            for variant in product_template.with_context(active_test=False).product_variant_ids
        }
        attribute_values = self.env["product.template.attribute.value"]

        for row in matrix.get("matrix", []):
            for cell in row:
                if cell.get("name"):
                    continue

                combination = attribute_values.browse(cell.get("ptav_ids", []))
                variant = variants_by_combination.get(
                    tuple(sorted(combination._without_no_variant_attributes().ids))
                )
                cell["default_code"] = variant.default_code or False if variant else False
                cell["variant_display_name"] = (
                    variant.with_context(display_default_code=False).display_name
                    if variant
                    else False
                )

        return matrix
