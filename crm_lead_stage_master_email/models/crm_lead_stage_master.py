from odoo import fields, models


class CrmLeadStageMaster(models.Model):
    _name = "crm.lead.stage.master"
    _description = "Lead Stage Master"
    _rec_name = "name"
    _order = "sequence, id"

    name = fields.Char(string="Stage Name", required=True, translate=True)
    sequence = fields.Integer(string="Sequence", default=1)
    type = fields.Selection(
        [
            ("lead", "Lead"),
            ("opportunity", "Opportunity"),
        ],
        string="Type",
        default="lead",
        required=True,
        index=True,
    )
    team_ids = fields.Many2many("crm.team", string="Sales Teams", ondelete="restrict")
    fold = fields.Boolean(
        string="Folded in Pipeline",
        help="This stage is folded in the kanban view when there are no records in this stage.",
    )
    requirements = fields.Text(
        string="Requirements",
        help="Internal requirements for this stage.",
    )
    send_email = fields.Boolean(string="Send Email on Stage Entry")
    mail_template_id = fields.Many2one(
        "mail.template",
        string="Email Template",
        domain="[('model_id.model', '=', 'crm.lead')]",
        ondelete="set null",
    )
    color = fields.Integer(string="Color", export_string_translation=False)
    active = fields.Boolean(default=True)
