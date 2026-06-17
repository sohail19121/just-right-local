from odoo import api, fields, models


class AuditComplianceFinding(models.Model):
    _name = "audit.compliance.finding"
    _description = "Audit Compliance Finding"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "due_date asc, id desc"
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    review_id = fields.Many2one(
        "audit.compliance.review",
        required=True,
        ondelete="cascade",
        tracking=True,
    )
    policy_id = fields.Many2one(
        "audit.compliance.policy",
        related="review_id.policy_id",
        store=True,
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="policy_id.company_id",
        store=True,
        readonly=True,
    )
    control_id = fields.Many2one(
        "audit.compliance.control",
        domain="[('policy_id', '=', policy_id)]",
        tracking=True,
    )
    owner_id = fields.Many2one(
        "res.users",
        string="Remediation Owner",
        tracking=True,
    )
    severity = fields.Selection(
        [
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        default="medium",
        required=True,
        tracking=True,
    )
    status = fields.Selection(
        [
            ("open", "Open"),
            ("in_progress", "In Progress"),
            ("mitigated", "Mitigated"),
            ("closed", "Closed"),
        ],
        default="open",
        required=True,
        tracking=True,
    )
    due_date = fields.Date(tracking=True)
    date_closed = fields.Date(copy=False, tracking=True)
    description = fields.Html()
    recommendation = fields.Text()
    overdue = fields.Boolean(compute="_compute_overdue")

    @api.depends("due_date", "status")
    def _compute_overdue(self):
        today = fields.Date.context_today(self)
        for record in self:
            record.overdue = bool(
                record.due_date
                and record.due_date < today
                and record.status not in {"mitigated", "closed"}
            )

    def action_start_progress(self):
        self.write({"status": "in_progress"})

    def action_mark_mitigated(self):
        self.write({"status": "mitigated"})

    def action_close(self):
        self.write(
            {
                "status": "closed",
                "date_closed": fields.Date.context_today(self),
            }
        )

    def action_reopen(self):
        self.write({"status": "open", "date_closed": False})
