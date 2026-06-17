from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    customer_invoice_history_count = fields.Integer(
        string="Customer Invoice History",
        compute="_compute_customer_invoice_history_count",
    )

    @api.depends("partner_id", "invoice_ids")
    def _compute_customer_invoice_history_count(self):
        account_move = self.env["account.move"]
        for order in self:
            if not order.partner_id:
                order.customer_invoice_history_count = 0
                continue
            domain = [
                ("commercial_partner_id", "=", order.partner_id.commercial_partner_id.id),
                ("move_type", "in", ("out_invoice", "out_refund")),
                ("state", "=", "posted"),
            ]
            if order.invoice_ids:
                domain.append(("id", "not in", order.invoice_ids.ids))
            order.customer_invoice_history_count = account_move.search_count(domain)

    def action_open_customer_invoice_history(self):
        self.ensure_one()
        if not self.id:
            raise UserError(_("Please save the quotation before opening invoice history."))
        if not self.partner_id:
            raise UserError(_("Please select a customer before opening invoice history."))

        wizard = self.env["sale.customer.invoice.history.wizard"].create(
            {"sale_order_id": self.id}
        )
        view = self.env.ref(
            "sale_customer_invoice_history.view_sale_customer_invoice_history_wizard_form"
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Customer Invoice History"),
            "res_model": "sale.customer.invoice.history.wizard",
            "view_mode": "form",
            "views": [(view.id, "form")],
            "res_id": wizard.id,
            "target": "new",
        }
