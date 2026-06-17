from odoo import _, fields, models
from odoo.exceptions import UserError


class CrmLead(models.Model):
    _inherit = "crm.lead"

    auto_create_project_hierarchy = fields.Boolean(
        string="Auto Create Project Hierarchy",
        default=True,
        help="When enabled, parent and sub-projects are created automatically when the opportunity is Won.",
    )
    parent_project_id = fields.Many2one(
        "project.project",
        string="Parent Project",
        copy=False,
        readonly=True,
    )
    phase_line_ids = fields.One2many(
        "crm.lead.phase.line",
        "lead_id",
        string="Project Phase Plan",
        copy=True,
    )
    phase_line_count = fields.Integer(
        string="Phase Count",
        compute="_compute_phase_line_count",
    )
    project_ids = fields.One2many(
        "project.project",
        "opportunity_id",
        string="Projects",
        readonly=True,
        copy=False,
    )
    project_count = fields.Integer(
        string="Project Count",
        compute="_compute_project_count",
    )

    def _compute_phase_line_count(self):
        for lead in self:
            lead.phase_line_count = len(lead.phase_line_ids)

    def _compute_project_count(self):
        data = self.env["project.project"].with_context(active_test=False)._read_group(
            [("opportunity_id", "in", self.ids)],
            ["opportunity_id"],
            ["__count"],
        )
        counts = {lead.id: count for lead, count in data}
        for lead in self:
            lead.project_count = counts.get(lead.id, 0)

    def action_view_parent_project(self):
        self.ensure_one()
        if not self.parent_project_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "name": _("Parent Project"),
            "res_model": "project.project",
            "view_mode": "form",
            "res_id": self.parent_project_id.id,
            "target": "current",
        }

    def action_view_project_ids(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("project.open_view_project_all")
        action["display_name"] = _("Projects")
        projects = self.with_context(active_test=False).project_ids
        if len(projects) == 1:
            action["views"] = [(False, "form")]
            action["res_id"] = projects.id
            action["domain"] = [("id", "=", projects.id)]
            action["context"] = {
                "default_opportunity_id": self.id,
                "default_partner_id": self.partner_id.id,
            }
            return action

        action["domain"] = [("opportunity_id", "=", self.id)]
        action["context"] = {
            "default_opportunity_id": self.id,
            "default_partner_id": self.partner_id.id,
        }
        return action

    def action_generate_project_hierarchy(self):
        opportunities = self.filtered(lambda lead: lead.type == "opportunity")
        if any(lead.won_status != "won" for lead in opportunities):
            raise UserError(_("Projects can only be generated for opportunities in Won status."))
        opportunities._ensure_project_hierarchy(force=True)
        return True

    def _prepare_parent_project_vals(self):
        self.ensure_one()
        return {
            "name": _("%s - Parent Project") % self.name,
            "partner_id": self.partner_id.id,
            "user_id": (self.user_id or self.env.user).id,
            "company_id": (self.company_id or self.env.company).id,
            "is_parent_project": True,
            "opportunity_id": self.id,
        }

    def _ensure_parent_project(self):
        self.ensure_one()
        if self.parent_project_id:
            return self.parent_project_id

        parent_project = self.env["project.project"].sudo().create(self._prepare_parent_project_vals())
        # Internal technical link write; keep chatter/email clean to avoid duplicate notifications on Won.
        self.sudo().with_context(tracking_disable=True, mail_notrack=True).write({
            "parent_project_id": parent_project.id
        })
        return parent_project

    def _ensure_phase_projects(self):
        for lead in self.filtered("parent_project_id"):
            for phase_line in lead.phase_line_ids.sorted("sequence"):
                phase_line._ensure_sub_project(lead.parent_project_id)

    def _ensure_project_hierarchy(self, force=False):
        for lead in self.filtered(lambda l: l.type == "opportunity"):
            if not force and not lead.auto_create_project_hierarchy:
                continue
            lead._ensure_parent_project()
            lead._ensure_phase_projects()

    def _handle_won_lost(self, old_status_by_lead, new_status_by_lead):
        result = super()._handle_won_lost(old_status_by_lead, new_status_by_lead)

        leads_reaching_won = self.env["crm.lead"]
        for lead in self.filtered(lambda l: l.type == "opportunity"):
            old_state = old_status_by_lead.get(lead.id, {"is_won": False})
            new_state = new_status_by_lead.get(lead.id, {"is_won": False})
            if new_state.get("is_won") and not old_state.get("is_won"):
                leads_reaching_won |= lead

        if leads_reaching_won:
            leads_reaching_won._ensure_project_hierarchy()

        return result
