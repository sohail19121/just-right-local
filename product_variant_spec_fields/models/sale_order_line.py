from odoo import _, api, fields, models
from odoo.exceptions import UserError


SPECIFICATION_FIELDS = (
    "display_product_name",
    "product_length",
    "product_width",
    "product_thickness",
    "product_color",
    "hs_code",
    "country_of_origin",
)


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    display_product_name = fields.Char(string="Display Product Name")
    product_length = fields.Float(string="Length", digits=(16, 3))
    product_width = fields.Float(string="Width", digits=(16, 3))
    product_thickness = fields.Float(string="Thickness", digits=(16, 3))
    product_color = fields.Char(string="Color")
    hs_code = fields.Char(string="HS Code")
    country_of_origin = fields.Many2one("res.country", string="Country of Origin")

    def _get_product_specification_vals(self, product=None):
        product = product or self.product_id
        if not product:
            return {
                "display_product_name": False,
                "product_length": 0.0,
                "product_width": 0.0,
                "product_thickness": 0.0,
                "product_color": False,
                "hs_code": False,
                "country_of_origin": False,
            }
        return product._get_product_specification_vals()

    @api.onchange("product_id")
    def _onchange_product_specification_fields(self):
        for line in self:
            line.update(line._get_product_specification_vals())

    @api.model_create_multi
    def create(self, vals_list):
        tracked_fields = set(SPECIFICATION_FIELDS)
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
            if not product:
                continue
            product_vals = product._get_product_specification_vals()
            for field_name in tracked_fields - set(vals):
                vals[field_name] = product_vals[field_name]
        return super().create(vals_list)

    def write(self, vals):
        if self.env.context.get("skip_product_specification_sync"):
            return super().write(vals)

        result = super().write(vals)
        tracked_fields = set(SPECIFICATION_FIELDS)
        if "product_id" in vals:
            missing_fields = tracked_fields - set(vals)
            for line in self:
                sync_vals = line._get_product_specification_vals()
                super(
                    SaleOrderLine,
                    line.with_context(skip_product_specification_sync=True),
                ).write({
                    field_name: sync_vals[field_name]
                    for field_name in missing_fields
                })
        return result

    def action_open_specification_wizard(self):
        self.ensure_one()
        if not self.id:
            raise UserError(
                _("Please save the quotation line before editing its specifications.")
            )
        if self.display_type:
            raise UserError(
                _("Specifications can only be edited for product lines.")
            )
        if not self.product_id:
            raise UserError(
                _("Please choose a product before editing its sale line specifications.")
            )

        wizard_field_values = {}
        for field_name in SPECIFICATION_FIELDS:
            value = self[field_name]
            if self._fields[field_name].type == "many2one":
                wizard_field_values[field_name] = value.id or False
            else:
                wizard_field_values[field_name] = value

        wizard_vals = {
            "sale_order_line_id": self.id,
            **wizard_field_values,
        }
        wizard = self.env["sale.order.line.specification.wizard"].create(wizard_vals)
        view = self.env.ref(
            "product_variant_spec_fields.view_sale_order_line_specification_wizard_form"
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Edit Sale Line Specifications"),
            "res_model": "sale.order.line.specification.wizard",
            "view_mode": "form",
            "views": [(view.id, "form")],
            "res_id": wizard.id,
            "target": "new",
        }

    def _get_sale_report_product_name(self):
        self.ensure_one()
        if self.display_product_name:
            return self.display_product_name.strip()
        if self.product_id.display_name:
            return self.product_id.display_name.strip()
        if self.name:
            return self.name.splitlines()[0].strip()
        return ""

    def _get_sale_report_extra_description(self):
        self.ensure_one()
        if not self.name:
            return ""

        name_lines = self.name.splitlines()
        first_line = name_lines[0].strip() if name_lines else ""
        remaining_lines = "\n".join(name_lines[1:]).strip()
        candidate_names = {
            candidate
            for candidate in (
                self.display_product_name.strip() if self.display_product_name else False,
                (self.product_id.display_name or "").strip(),
            )
            if candidate
        }
        if first_line in candidate_names:
            return remaining_lines
        if candidate_names:
            return self.name.strip()
        return remaining_lines

    def _get_sale_report_specification_summary(self):
        self.ensure_one()
        parts = []
        if self.product_length:
            parts.append(_("L: %s") % f"{self.product_length:.3f}")
        if self.product_width:
            parts.append(_("W: %s") % f"{self.product_width:.3f}")
        if self.product_thickness:
            parts.append(_("T: %s") % f"{self.product_thickness:.3f}")
        if self.hs_code:
            parts.append(_("HS: %s") % self.hs_code)
        if self.country_of_origin:
            parts.append(_("COO: %s") % self.country_of_origin.display_name)
        return " | ".join(parts)

    def _prepare_invoice_line(self, **optional_values):
        """Carry the sale line specification fields onto the invoice line so the
        invoice prints the exact same product specifications as the sale order."""
        values = super()._prepare_invoice_line(**optional_values)
        move_line_fields = self.env["account.move.line"]._fields
        for field_name in SPECIFICATION_FIELDS:
            if field_name not in move_line_fields:
                continue
            value = self[field_name]
            if self._fields[field_name].type == "many2one":
                value = value.id or False
            values[field_name] = value
        return values
