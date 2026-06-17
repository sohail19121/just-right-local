from dateutil.relativedelta import relativedelta

from odoo import fields, models


class AuditCompliancePolicy(models.Model):
    _name = "audit.compliance.policy"
    _description = "Audit Compliance Policy"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name"
    _check_company_auto = True

    name = fields.Char(required=True, tracking=True)
    reference = fields.Char(copy=False, tracking=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
    )
    owner_id = fields.Many2one(
        "res.users",
        string="Policy Owner",
        default=lambda self: self.env.user,
        tracking=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("active", "Active"),
            ("review", "Under Review"),
            ("retired", "Retired"),
        ],
        default="draft",
        required=True,
        tracking=True,
    )
    review_frequency = fields.Selection(
        [
            ("monthly", "Monthly"),
            ("quarterly", "Quarterly"),
            ("half_yearly", "Half-Yearly"),
            ("yearly", "Yearly"),
        ],
        default="quarterly",
        required=True,
        tracking=True,
    )
    next_review_date = fields.Date(tracking=True)
    description = fields.Html()
    scope = fields.Text()
    control_ids = fields.One2many(
        "audit.compliance.control",
        "policy_id",
        string="Controls",
    )
    review_ids = fields.One2many(
        "audit.compliance.review",
        "policy_id",
        string="Reviews",
    )
    control_count = fields.Integer(compute="_compute_counts")
    review_count = fields.Integer(compute="_compute_counts")
    finding_count = fields.Integer(compute="_compute_counts")

    def _compute_counts(self):
        control_model = self.env["audit.compliance.control"]
        review_model = self.env["audit.compliance.review"]
        finding_model = self.env["audit.compliance.finding"]
        for record in self:
            record.control_count = control_model.search_count([("policy_id", "=", record.id)])
            record.review_count = review_model.search_count([("policy_id", "=", record.id)])
            record.finding_count = finding_model.search_count([("policy_id", "=", record.id)])

    def _get_next_review_date(self, base_date=False):
        self.ensure_one()
        base_date = fields.Date.to_date(base_date) if base_date else fields.Date.context_today(self)
        delta_by_frequency = {
            "monthly": relativedelta(months=1),
            "quarterly": relativedelta(months=3),
            "half_yearly": relativedelta(months=6),
            "yearly": relativedelta(years=1),
        }
        return base_date + delta_by_frequency[self.review_frequency]

    def action_activate(self):
        for record in self:
            values = {"state": "active"}
            if not record.next_review_date:
                values["next_review_date"] = record._get_next_review_date()
            record.write(values)

    def action_request_review(self):
        self.write({"state": "review"})

    def action_retire(self):
        self.write({"state": "retired"})

    def action_reset_to_draft(self):
        self.write({"state": "draft"})

    def action_view_controls(self):
        self.ensure_one()
        action = self.env.ref(
            "advanced_audit_compliance.action_audit_compliance_control"
        ).read()[0]
        action["domain"] = [("policy_id", "=", self.id)]
        action["context"] = {"default_policy_id": self.id}
        return action

    def action_view_reviews(self):
        self.ensure_one()
        action = self.env.ref(
            "advanced_audit_compliance.action_audit_compliance_review"
        ).read()[0]
        action["domain"] = [("policy_id", "=", self.id)]
        action["context"] = {"default_policy_id": self.id}
        return action
