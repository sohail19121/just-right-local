from odoo import api, fields, models
from odoo.fields import Command


class CrmLeadPhaseLine(models.Model):
    _name = "crm.lead.phase.line"
    _description = "Opportunity Phase Line"
    _order = "sequence, id"

    sequence = fields.Integer(default=10)
    lead_id = fields.Many2one(
        "crm.lead",
        string="Opportunity",
        required=True,
        ondelete="cascade",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="lead_id.company_id",
        store=True,
        readonly=True,
    )
    name = fields.Char(string="Phase Name", required=True)
    responsible_user_id = fields.Many2one(
        "res.users",
        string="Phase Owner",
        required=True,
        default=lambda self: self.env.user,
    )
    vendor_ids = fields.Many2many(
        "res.partner",
        "crm_lead_phase_line_vendor_rel",
        "line_id",
        "partner_id",
        string="Vendors",
        domain="[('supplier_rank', '>', 0)]",
    )
    notes = fields.Text(string="Notes")
    sub_project_id = fields.Many2one(
        "project.project",
        string="Sub-Project",
        copy=False,
        readonly=True,
        ondelete="set null",
    )

    def _prepare_sub_project_vals(self, parent_project):
        self.ensure_one()
        manager = self.responsible_user_id or self.lead_id.user_id or self.env.user
        return {
            "name": self.name,
            "partner_id": self.lead_id.partner_id.id,
            "user_id": manager.id,
            "company_id": (self.lead_id.company_id or self.env.company).id,
            "parent_project_id": parent_project.id,
            "is_parent_project": False,
            "opportunity_id": self.lead_id.id,
            "phase_line_id": self.id,
            "vendor_ids": [Command.set(self.vendor_ids.ids)],
        }

    def _sync_generated_records(self):
        for line in self:
            manager = line.responsible_user_id or line.lead_id.user_id or line.env.user
            parent_project = line.lead_id.parent_project_id or line.sub_project_id.parent_project_id

            if line.sub_project_id:
                project_vals = {
                    "name": line.name,
                    "user_id": manager.id,
                    "partner_id": line.lead_id.partner_id.id,
                    "company_id": (line.lead_id.company_id or line.env.company).id,
                    "opportunity_id": line.lead_id.id,
                    "phase_line_id": line.id,
                    "is_parent_project": False,
                    "vendor_ids": [Command.set(line.vendor_ids.ids)],
                }
                if parent_project:
                    project_vals["parent_project_id"] = parent_project.id
                line.sub_project_id.sudo().write(project_vals)
                if line.vendor_ids:
                    line.sub_project_id.sudo().message_subscribe(partner_ids=line.vendor_ids.ids)

    def _ensure_sub_project(self, parent_project):
        self.ensure_one()

        sub_project = self.sub_project_id
        if not sub_project:
            sub_project = self.env["project.project"].sudo().create(self._prepare_sub_project_vals(parent_project))

        link_vals = {"sub_project_id": sub_project.id}
        if self.sub_project_id != sub_project:
            self.sudo().write(link_vals)
        self._sync_generated_records()

        if self.vendor_ids:
            sub_project.sudo().message_subscribe(partner_ids=self.vendor_ids.ids)

        return sub_project

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines._sync_generated_records()
        won_leads = lines.mapped("lead_id").filtered(lambda lead: lead.won_status == "won")
        auto_create_leads = won_leads.filtered(lambda lead: lead.auto_create_project_hierarchy and not lead.parent_project_id)
        if auto_create_leads:
            auto_create_leads._ensure_project_hierarchy()
        won_leads.filtered("parent_project_id")._ensure_phase_projects()
        return lines

    def write(self, vals):
        result = super().write(vals)

        tracked_fields = {"name", "sequence", "responsible_user_id", "vendor_ids", "lead_id"}
        if tracked_fields.intersection(vals):
            won_leads = self.mapped("lead_id").filtered(lambda lead: lead.won_status == "won")
            auto_create_leads = won_leads.filtered(lambda lead: lead.auto_create_project_hierarchy and not lead.parent_project_id)
            if auto_create_leads:
                auto_create_leads._ensure_project_hierarchy()
            won_leads.filtered("parent_project_id")._ensure_phase_projects()
            self._sync_generated_records()

        return result
