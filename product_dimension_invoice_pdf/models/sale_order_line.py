from odoo import api, fields, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    invoice_product_name = fields.Char(string="Document Product Name")

    def _get_invoice_product_name_vals(self, product=None):
        product = product or self.product_id
        return {
            "invoice_product_name": (
                product._get_configured_document_product_name() if product else False
            ),
        }

    @api.onchange("product_id")
    def _onchange_invoice_product_name(self):
        for line in self:
            line.update(line._get_invoice_product_name_vals())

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
        return super().create(vals_list)

    def write(self, vals):
        if self.env.context.get("skip_invoice_product_name_sync"):
            return super().write(vals)

        result = super().write(vals)
        if "product_id" in vals:
            for line in self:
                if "invoice_product_name" not in vals:
                    super(SaleOrderLine, line.with_context(skip_invoice_product_name_sync=True)).write(
                        line._get_invoice_product_name_vals()
                    )
        return result

    def _get_sale_report_product_name(self):
        self.ensure_one()
        if self.invoice_product_name:
            return self.invoice_product_name.strip()
        if self.name:
            return self.name.splitlines()[0].strip()
        return self.product_id.display_name or ""

    def _get_sale_report_extra_description(self):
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

    def _prepare_invoice_line(self, **optional_values):
        values = super()._prepare_invoice_line(**optional_values)
        if self.invoice_product_name:
            values["invoice_product_name"] = self.invoice_product_name
        return values
