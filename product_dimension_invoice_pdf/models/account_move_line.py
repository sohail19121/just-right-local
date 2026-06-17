from odoo import api, fields, models,_
from odoo.exceptions import UserError
import json


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    invoice_product_name = fields.Char(string="Document Product Name")
    product_dimension_length = fields.Float(string="Length", digits=(16, 3))
    product_dimension_width = fields.Float(string="Width", digits=(16, 3))
    product_dimension_thickness = fields.Float(string="Thickness", digits=(16, 3))

    def _get_invoice_product_name_vals(self, product=None):
        product = product or self.product_id
        return {
            "invoice_product_name": product._get_document_product_name() if product else False,
        }

    def _get_product_dimension_snapshot_vals(self, product=None):
        product = product or self.product_id
        return {
            "product_dimension_length": (
                product.variant_dimension_length or product.dimension_length
            ) if product else 0.0,
            "product_dimension_width": (
                product.variant_dimension_width or product.dimension_width
            ) if product else 0.0,
            "product_dimension_thickness": (
                product.variant_dimension_thickness or product.dimension_thickness
            ) if product else 0.0,
        }

    @api.onchange("product_id")
    def _onchange_product_dimension_snapshot(self):
        for line in self:
            line.update(line._get_invoice_product_name_vals())
            line.update(line._get_product_dimension_snapshot_vals())

    @api.model_create_multi
    def create(self, vals_list):
        product_ids = {
            vals.get("product_id")
            for vals in vals_list
            if vals.get("product_id")
        }
        products = {
            product.id: product
            for product in self.env["product.product"].browse(product_ids)
        }
        for vals in vals_list:
            product = products.get(vals.get("product_id"))
            if product and "invoice_product_name" not in vals:
                vals.update(self._get_invoice_product_name_vals(product))
            vals.update(self._get_product_dimension_snapshot_vals(product))
        return super().create(vals_list)

    def write(self, vals):
        if self.env.context.get("skip_product_dimension_snapshot"):
            return super().write(vals)

        result = super().write(vals)
        if "product_id" in vals:
            for line in self:
                if "invoice_product_name" not in vals:
                    super(AccountMoveLine, line.with_context(skip_product_dimension_snapshot=True)).write(
                        line._get_invoice_product_name_vals()
                    )
                super(AccountMoveLine, line.with_context(skip_product_dimension_snapshot=True)).write(
                    line._get_product_dimension_snapshot_vals()
                )
        return result

    def _get_invoice_report_product_name(self):
        self.ensure_one()
        if self.invoice_product_name:
            return self.invoice_product_name.strip()
        if self.name:
            return self.name.splitlines()[0].strip()
        return self.product_id.display_name or ""

    def _get_invoice_report_extra_description(self):
        self.ensure_one()
        if not self.name:
            return ""

        name_lines = self.name.splitlines()
        first_line = name_lines[0].strip() if name_lines else ""
        remaining_lines = "\n".join(name_lines[1:]).strip()

        if self.invoice_product_name:
            candidate_names = {
                self.invoice_product_name.strip(),
                (self.product_id.display_name or "").strip(),
            }
            if first_line in candidate_names:
                return remaining_lines
            return self.name.strip()

        return remaining_lines
    
    

