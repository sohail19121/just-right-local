from odoo import fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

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

    def button_approve(self, force=False):
        result = super().button_approve(force=force)
        self._sync_intercompany_receipt_locations()
        return result

    def _sync_intercompany_receipt_locations(self):
        for order in self.filtered("intercompany_destination_location_id"):
            destination_location = order.intercompany_destination_location_id
            pickings = order.picking_ids.filtered(
                lambda picking: picking.state not in ("done", "cancel") and picking.picking_type_code == "incoming"
            )
            pickings_to_update = pickings.filtered(lambda picking: picking.location_dest_id != destination_location)
            moves_to_update = pickings.move_ids.filtered(
                lambda move: move.state != "cancel" and move.location_dest_id != destination_location
            )
            move_lines_to_update = pickings.move_line_ids.filtered(lambda line: line.location_dest_id != destination_location)
            if pickings_to_update:
                pickings_to_update.write({"location_dest_id": destination_location.id})
            if moves_to_update:
                moves_to_update.write({"location_dest_id": destination_location.id})
            if move_lines_to_update:
                move_lines_to_update.write({"location_dest_id": destination_location.id})


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    intercompany_transfer_line_id = fields.Many2one(
        "intercompany.transfer.line",
        string="Intercompany Transfer Line",
        copy=False,
        index=True,
    )
