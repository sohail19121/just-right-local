from odoo import _, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    intercompany_transfer_count = fields.Integer(
        string="Intercompany Transfer Count",
        compute="_compute_intercompany_transfer_count",
    )
    intercompany_transfer_id = fields.Many2one(
        "intercompany.transfer",
        string="Intercompany Transfer",
        copy=False,
        index=True,
    )
    intercompany_source_location_id = fields.Many2one(
        "stock.location",
        string="Intercompany Source Location",
        copy=False,
    )
    intercompany_destination_location_id = fields.Many2one(
        "stock.location",
        string="Intercompany Destination Location",
        copy=False,
    )

    def _compute_intercompany_transfer_count(self):
        for order in self:
            order.intercompany_transfer_count = 1 if order.intercompany_transfer_id else 0

    def action_confirm(self):
        result = super().action_confirm()
        self._sync_intercompany_delivery_locations()
        return result

    def action_open_intercompany_transfer(self):
        self.ensure_one()
        if not self.intercompany_transfer_id:
            raise UserError(_("No intercompany transfer is linked to this sale order."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Intercompany Transfer"),
            "res_model": "intercompany.transfer",
            "view_mode": "form",
            "views": [(False, "form")],
            "res_id": self.intercompany_transfer_id.id,
        }

    def _sync_intercompany_delivery_locations(self):
        for order in self.filtered("intercompany_source_location_id"):
            source_location = order.intercompany_source_location_id
            pickings = order.picking_ids.filtered(
                lambda picking: picking.state not in ("done", "cancel") and picking.picking_type_code == "outgoing"
            )
            pickings_to_update = pickings.filtered(lambda picking: picking.location_id != source_location)
            moves_to_update = pickings.move_ids.filtered(
                lambda move: move.state != "cancel" and move.location_id != source_location
            )
            move_lines_to_update = pickings.move_line_ids.filtered(lambda line: line.location_id != source_location)
            if pickings_to_update:
                pickings_to_update.write({"location_id": source_location.id})
            if moves_to_update:
                moves_to_update.write({"location_id": source_location.id})
            if move_lines_to_update:
                move_lines_to_update.write({"location_id": source_location.id})


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    intercompany_transfer_line_id = fields.Many2one(
        "intercompany.transfer.line",
        string="Intercompany Transfer Line",
        copy=False,
        index=True,
    )
