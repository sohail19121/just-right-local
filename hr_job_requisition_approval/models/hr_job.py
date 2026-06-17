from odoo import api, fields, models


class HrJob(models.Model):
    _inherit = "hr.job"

    requisition_ids = fields.One2many(
        "hr.job.requisition",
        "job_id",
        string="Requisitions",
    )
    requisition_count = fields.Integer(
        string="Requisitions",
        compute="_compute_requisition_count",
    )

    @api.depends("requisition_ids")
    def _compute_requisition_count(self):
        data = self.env["hr.job.requisition"].with_context(active_test=False)._read_group(
            [("job_id", "in", self.ids)],
            ["job_id"],
            ["__count"],
        )
        count_by_job = {job.id: count for job, count in data}
        for job in self:
            job.requisition_count = count_by_job.get(job.id, 0)

    def action_view_requisitions(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "hr_job_requisition_approval.action_hr_job_requisition"
        )
        action["domain"] = [("job_id", "=", self.id)]
        action["context"] = {
            "default_requested_job_title": self.name,
            "default_job_id": self.id,
            "default_department_id": self.department_id.id,
            "default_manager_user_id": self.department_id.manager_id.user_id.id,
            "default_hr_recruiter_id": self.user_id.id,
            "default_requested_positions": max(self.no_of_recruitment, 1),
            "default_company_id": self.company_id.id or self.env.company.id,
        }
        return action
