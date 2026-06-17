from markupsafe import Markup

from odoo import _, fields, models
from odoo.tools import float_compare, html_escape

from odoo.addons.product_variant_spec_fields.models.sale_order_line import (
    SPECIFICATION_FIELDS,
)


class SaleOrderLineSpecificationWizard(models.TransientModel):
    _name = "sale.order.line.specification.wizard"
    _description = "Sale Order Line Specification Wizard"

    sale_order_line_id = fields.Many2one(
        "sale.order.line",
        string="Sale Order Line",
        required=True,
        readonly=True,
    )
    order_id = fields.Many2one(
        related="sale_order_line_id.order_id",
        string="Sale Order",
        readonly=True,
    )
    product_id = fields.Many2one(
        related="sale_order_line_id.product_id",
        string="Product",
        readonly=True,
    )
    display_product_name = fields.Char(string="Display Product Name")
    product_length = fields.Float(string="Length", digits=(16, 3))
    product_width = fields.Float(string="Width", digits=(16, 3))
    product_thickness = fields.Float(string="Thickness", digits=(16, 3))
    product_color = fields.Char(string="Color")
    hs_code = fields.Char(string="HS Code")
    country_of_origin = fields.Many2one("res.country", string="Country of Origin")

    def _format_specification_value(self, field_name, value):
        field = self._fields[field_name]
        if field.type == "float":
            return f"{(value or 0.0):.3f}"
        if field.type == "many2one":
            return value.display_name if value else _("Empty")
        return value or _("Empty")

    def _get_changed_specifications(self):
        self.ensure_one()
        changed_fields = []
        for field_name in SPECIFICATION_FIELDS:
            field = self._fields[field_name]
            old_value = self.sale_order_line_id[field_name]
            new_value = self[field_name]
            if field.type == "float":
                has_changed = (
                    float_compare(
                        old_value or 0.0,
                        new_value or 0.0,
                        precision_digits=3,
                    )
                    != 0
                )
            elif field.type == "many2one":
                has_changed = (old_value.id or False) != (new_value.id or False)
            else:
                has_changed = (old_value or False) != (new_value or False)
            if has_changed:
                changed_fields.append(
                    (
                        field.string,
                        self._format_specification_value(field_name, old_value),
                        self._format_specification_value(field_name, new_value),
                    )
                )
        return changed_fields

    def _post_specification_change_message(self, changed_fields):
        self.ensure_one()
        if not changed_fields:
            return

        product_label = (
            self.sale_order_line_id.product_id.display_name
            or self.sale_order_line_id.name
            or _("Unnamed Product")
        )
        list_items = Markup("").join(
            Markup("<li><strong>%s</strong>: %s &rarr; %s</li>")
            % (
                html_escape(label),
                html_escape(old_value),
                html_escape(new_value),
            )
            for label, old_value, new_value in changed_fields
        )
        body = Markup(
            "<p>%s</p>"
            "<p><strong>%s</strong></p>"
            "<ul>%s</ul>"
        ) % (
            html_escape(
                _("Sale line specifications updated by %s.") % self.env.user.name
            ),
            html_escape(_("Product: %s") % product_label),
            list_items,
        )
        self.sale_order_line_id.order_id.message_post(
            body=body,
            subtype_xmlid="mail.mt_note",
        )

    def action_apply(self):
        self.ensure_one()
        changed_fields = self._get_changed_specifications()
        if changed_fields:
            self.sale_order_line_id.write(
                {
                    "display_product_name": self.display_product_name,
                    "product_length": self.product_length,
                    "product_width": self.product_width,
                    "product_thickness": self.product_thickness,
                    "product_color": self.product_color,
                    "hs_code": self.hs_code,
                    "country_of_origin": self.country_of_origin.id,
                }
            )
            self._post_specification_change_message(changed_fields)
        return {"type": "ir.actions.act_window_close"}
