from odoo import models, fields


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Expose the Sale Approver group through Settings so admins can easily
    # assign/remove users without going to Technical > Users.
    group_sale_approver = fields.Boolean(
        string='Sale Approval',
        implied_group='sale_approval_custom.group_sale_approver',
        help='Enable to configure Sale Approver users who must approve quotations '
             'before they can be sent to customers.',
    )
