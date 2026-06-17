from odoo import api, fields, models


class CrmLead(models.Model):
    _inherit = "crm.lead"

    lead_stage_master_id = fields.Many2one(
        "crm.lead.stage.master",
        string="Lead Stage",
        index=True,
        tracking=True,
        compute="_compute_lead_stage_master_id",
        readonly=False,
        store=True,
        copy=False,
        group_expand="_read_group_lead_stage_master_ids",
        domain="['&', ('type', '=', 'lead'), '|', ('team_ids', '=', False), ('team_ids', 'in', team_id)]",
    )
    lead_stage_color = fields.Integer(
        string="Lead Stage Color",
        related="lead_stage_master_id.color",
        export_string_translation=False,
    )

    @api.depends("team_id", "type")
    def _compute_lead_stage_master_id(self):
        for lead in self:
            if lead.type != "lead":
                lead.lead_stage_master_id = False
                continue
            if not lead.lead_stage_master_id or (
                lead.team_id
                and lead.lead_stage_master_id.team_ids
                and lead.team_id not in lead.lead_stage_master_id.team_ids
            ):
                lead.lead_stage_master_id = lead._lead_stage_find(domain=[("fold", "=", False)]).id

    @api.model
    def _read_group_lead_stage_master_ids(self, stages, domain):
        team_id = self.env.context.get("default_team_id")
        team_ids = self.env.user.crm_team_ids._ids if self.env.context.get("show_user_team_stages") else ()
        team_ids += (team_id,) if team_id else ()

        search_domain = ["&", ("type", "=", "lead"), "|", ("id", "in", stages.ids), ("team_ids", "=", False)]
        if team_ids:
            search_domain = [
                "&",
                ("type", "=", "lead"),
                "|",
                ("id", "in", stages.ids),
                "|",
                ("team_ids", "=", False),
                ("team_ids", "in", team_ids),
            ]

        stage_ids = stages.sudo()._search(search_domain, order=stages._order)
        return stages.browse(stage_ids)

    def _lead_stage_find(self, team_id=False, domain=None, order="sequence, id", limit=1):
        team_ids = set()
        if team_id:
            team_ids.add(team_id)
        for lead in self:
            if lead.team_id:
                team_ids.add(lead.team_id.id)

        if team_ids:
            search_domain = [
                "&",
                ("type", "=", "lead"),
                "|",
                ("team_ids", "=", False),
                ("team_ids", "in", list(team_ids)),
            ]
        else:
            search_domain = ["&", ("type", "=", "lead"), ("team_ids", "=", False)]

        if domain:
            search_domain += list(domain)

        return self.env["crm.lead.stage.master"].search(search_domain, order=order, limit=limit)

    def write(self, vals):
        stage = self.env["crm.lead.stage.master"]
        leads_to_notify = self.env["crm.lead"]

        if vals.get("lead_stage_master_id"):
            stage = self.env["crm.lead.stage.master"].browse(vals["lead_stage_master_id"])
            leads_to_notify = self.filtered(
                lambda lead: lead.type == "lead" and lead.lead_stage_master_id.id != stage.id
            )

        result = super().write(vals)

        if stage and leads_to_notify:
            leads_to_notify.filtered(
                lambda lead: lead.type == "lead" and lead.lead_stage_master_id == stage
            )._send_lead_stage_email(stage)

        return result

    def _send_lead_stage_email(self, stage):
        stage.ensure_one()
        if not stage.send_email or not stage.mail_template_id:
            return

        template = stage.mail_template_id.sudo()
        for lead in self.filtered(lambda rec: rec.email_from or rec.partner_id.email):
            lang = lead.lang_id.code or lead.partner_id.lang or self.env.user.lang
            template.with_context(lang=lang).send_mail(
                lead.id,
                force_send=True,
                raise_exception=False,
            )
