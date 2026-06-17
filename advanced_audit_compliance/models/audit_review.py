from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AuditComplianceReview(models.Model):
    _name = "audit.compliance.review"
    _description = "Audit Compliance Review"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "review_date desc, id desc"
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    policy_id = fields.Many2one(
        "audit.compliance.policy",
        required=True,
        ondelete="cascade",
        tracking=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="policy_id.company_id",
        store=True,
        readonly=True,
    )
    auditor_id = fields.Many2one(
        "res.users",
        string="Auditor",
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
    )
    review_date = fields.Date(
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    deadline = fields.Date(tracking=True)
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("in_progress", "In Progress"),
            ("done", "Completed"),
            ("cancelled", "Cancelled"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    result = fields.Selection(
        [
            ("not_tested", "Not Tested"),
            ("compliant", "Compliant"),
            ("partially_compliant", "Partially Compliant"),
            ("non_compliant", "Non-Compliant"),
        ],
        default="not_tested",
        required=True,
        tracking=True,
    )
    summary = fields.Html()
    finding_ids = fields.One2many(
        "audit.compliance.finding",
        "review_id",
        string="Findings",
    )
    finding_count = fields.Integer(compute="_compute_finding_count")

    @api.depends("finding_ids")
    def _compute_finding_count(self):
        for record in self:
            record.finding_count = len(record.finding_ids)

    @api.constrains("review_date", "deadline")
    def _check_deadline(self):
        for record in self:
            if record.deadline and record.review_date and record.deadline < record.review_date:
                raise ValidationError("The deadline cannot be earlier than the review date.")

    def action_start(self):
        self.write({"state": "in_progress"})

    def action_complete(self):
        for record in self:
            record.write({"state": "done"})
            if record.policy_id.state != "retired":
                record.policy_id.write(
                    {
                        "state": "active",
                        "next_review_date": record.policy_id._get_next_review_date(record.review_date),
                    }
                )
            reviewed_controls = record.finding_ids.mapped("control_id")
            if reviewed_controls:
                reviewed_controls.write({"last_review_date": record.review_date})

    def action_cancel(self):
        self.write({"state": "cancelled"})

    def action_reset_to_draft(self):
        self.write({"state": "draft"})

    def action_view_findings(self):
        self.ensure_one()
        action = self.env.ref(
            "advanced_audit_compliance.action_audit_compliance_finding"
        ).read()[0]
        action["domain"] = [("review_id", "=", self.id)]
        action["context"] = {
            "default_review_id": self.id,
            "default_policy_id": self.policy_id.id,
        }
        return action
