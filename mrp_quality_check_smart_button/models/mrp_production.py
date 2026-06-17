from odoo import fields, models


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    quality_check_count = fields.Integer(
        string="Quality Checks",
        compute="_compute_quality_check_count",
    )

    def _compute_quality_check_count(self):
        quality_check_model = self.env["quality.check"]
        for production in self:
            production.quality_check_count = quality_check_model.search_count(
                production._get_all_quality_check_domain()
            )

    def _get_all_quality_check_domain(self):
        self.ensure_one()
        return [("production_id", "=", self.id)]

    def action_open_mo_quality_checks(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id(
            "quality_control.quality_check_action_main"
        )
        action["domain"] = self._get_all_quality_check_domain()
        action["context"] = {
            **self.env.context,
            "default_production_id": self.id,
            "search_default_production_id": self.id,
        }
        return action
