from odoo import fields, models


class AccountMove(models.Model):
    _inherit = "account.move"

    trade_type = fields.Selection(
        [
            ("export", "Export"),
            ("local", "Local"),
        ],
        string="Trade Type",
        help="Classifies the invoice as Export or Local.",
    )
