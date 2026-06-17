from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ProjectProject(models.Model):
    _inherit = "project.project"

    is_parent_project = fields.Boolean(
        string="Is Parent Project",
        copy=False,
        help="Technical flag used to identify the top-level project generated from a won opportunity.",
    )
    parent_project_id = fields.Many2one(
        "project.project",
        string="Parent Project",
        copy=False,
        ondelete="restrict",
    )
    child_project_ids = fields.One2many(
        "project.project",
        "parent_project_id",
        string="Sub-Projects",
    )
    child_project_count = fields.Integer(
        string="Sub-Project Count",
        compute="_compute_child_project_count",
    )
    opportunity_id = fields.Many2one(
        "crm.lead",
        string="Opportunity",
        copy=False,
        index=True,
        ondelete="set null",
        groups="sales_team.group_sale_salesman,sales_team.group_sale_manager",
    )
    phase_line_id = fields.Many2one(
        "crm.lead.phase.line",
        string="Opportunity Phase Line",
        copy=False,
        ondelete="set null",
    )
    vendor_ids = fields.Many2many(
        "res.partner",
        "project_project_vendor_rel",
        "project_id",
        "partner_id",
        string="Vendors",
        domain="[('supplier_rank', '>', 0)]",
        help="Vendors relevant for this project or sub-project.",
    )

    @api.depends("child_project_ids")
    def _compute_child_project_count(self):
        for project in self:
            project.child_project_count = len(project.child_project_ids)

    @api.model_create_multi
    def create(self, vals_list):
        can_link_opportunity = (
            self.env.user.has_group("sales_team.group_sale_salesman")
            or self.env.user.has_group("sales_team.group_sale_manager")
        )
        for vals in vals_list:
            parent_id = vals.get("parent_project_id")
            if not parent_id:
                continue
            parent_project = self.browse(parent_id)
            if not parent_project.exists():
                continue

            vals.setdefault("is_parent_project", False)
            if not vals.get("partner_id") and parent_project.partner_id:
                vals["partner_id"] = parent_project.partner_id.id
            if not vals.get("user_id") and parent_project.user_id:
                vals["user_id"] = parent_project.user_id.id
            if can_link_opportunity and not vals.get("opportunity_id") and parent_project.opportunity_id:
                vals["opportunity_id"] = parent_project.opportunity_id.id

        return super().create(vals_list)

    @api.constrains("parent_project_id")
    def _check_parent_project_recursion(self):
        if self._has_cycle("parent_project_id"):
            raise ValidationError(_("Recursive parent/sub-project relationships are not allowed."))

    def action_view_child_projects(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": _("Sub-Projects"),
            "res_model": "project.project",
            "view_mode": "list,kanban,form",
            "domain": [("parent_project_id", "=", self.id)],
            "context": {
                "create": False,
                "default_parent_project_id": self.id,
                "default_partner_id": self.partner_id.id,
                "default_user_id": self.user_id.id,
                "default_is_parent_project": False,
            },
        }

    def action_view_opportunity(self):
        self.ensure_one()
        if not self.opportunity_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "name": _("Opportunity"),
            "res_model": "crm.lead",
            "view_mode": "form",
            "res_id": self.opportunity_id.id,
            "target": "current",
        }
