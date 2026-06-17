from odoo import fields, models


class AuditComplianceControl(models.Model):
    _name = "audit.compliance.control"
    _description = "Audit Compliance Control"
    _order = "policy_id, name"
    _check_company_auto = True

    name = fields.Char(required=True)
    reference = fields.Char(copy=False)
    policy_id = fields.Many2one(
        "audit.compliance.policy",
        required=True,
        ondelete="cascade",
    )
    company_id = fields.Many2one(
        "res.company",
        related="policy_id.company_id",
        store=True,
        readonly=True,
    )
    owner_id = fields.Many2one(
        "res.users",
        string="Control Owner",
        default=lambda self: self.env.user,
    )
    risk_level = fields.Selection(
        [
            ("low", "Low"),
            ("medium", "Medium"),
            ("high", "High"),
            ("critical", "Critical"),
        ],
        default="medium",
        required=True,
    )
    active = fields.Boolean(default=True)
    last_review_date = fields.Date()
    description = fields.Html()
    test_procedure = fields.Text()
    evidence_required = fields.Text()
