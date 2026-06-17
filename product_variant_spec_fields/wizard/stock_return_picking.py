from odoo import _, Command, fields, models
from odoo.exceptions import UserError


class StockReturnPicking(models.TransientModel):
    _inherit = "stock.return.picking"

    return_reason_ids = fields.Many2many(
        "stock.return.reason",
        string="Return Reasons",
    )
    return_additional_remarks = fields.Text(string="Additional Remarks")

    def _validate_return_details(self):
        self.ensure_one()
        if not self.return_reason_ids:
            raise UserError(
                _("Please select at least one return reason before creating the return.")
            )

    def _prepare_picking_default_values(self):
        values = super()._prepare_picking_default_values()
        values.update(
            {
                "return_reason_ids": [Command.set(self.return_reason_ids.ids)],
                "return_additional_remarks": self.return_additional_remarks or False,
            }
        )
        return values

    def action_create_returns(self):
        self.ensure_one()
        self._validate_return_details()
        return super().action_create_returns()
