from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    is_logistics_charge = fields.Boolean(
        string="Logistics Charge",
        help="Use this service product as a selectable logistics charge on deliveries and receipts.",
    )

    @api.onchange("is_logistics_charge")
    def _onchange_is_logistics_charge(self):
        for product in self:
            if not product.is_logistics_charge:
                continue
            product.type = "service"
            product.sale_ok = False
            product.purchase_ok = False

    @api.constrains("is_logistics_charge", "type")
    def _check_logistics_charge_type(self):
        for product in self:
            if product.is_logistics_charge and product.type != "service":
                raise ValidationError(_("Logistics charge products must use the Service product type."))
