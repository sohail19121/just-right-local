from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class AccountAnalyticLine(models.Model):
    _inherit = "account.analytic.line"

    eta_covered_qty = fields.Float(string="ETA Covered", copy=False)
    eta_uom_id = fields.Many2one(
        "uom.uom",
        string="ETA UoM",
        readonly=True,
        copy=False,
    )

    @api.model
    def _get_eta_task(self, vals):
        task_id = vals.get("task_id") or self.env.context.get("default_task_id")
        return self.env["project.task"].browse(task_id) if task_id else self.env["project.task"]

    @api.model
    def _get_eta_uom_for_task(self, task):
        return task.eta_uom_id

    @api.model
    def _prepare_eta_vals(self, vals):
        vals = dict(vals)
        task = self._get_eta_task(vals)
        if task:
            vals.setdefault("task_id", task.id)
            eta_uom = self._get_eta_uom_for_task(task)
            vals["eta_uom_id"] = eta_uom.id if eta_uom else False
        elif "task_id" in vals and not vals.get("task_id"):
            vals["eta_uom_id"] = False
        return vals

    @api.onchange("task_id")
    def _onchange_task_id_set_eta_uom(self):
        if self.task_id:
            self.eta_uom_id = self._get_eta_uom_for_task(self.task_id)
        else:
            self.eta_uom_id = False
            self.eta_covered_qty = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        vals_list = [self._prepare_eta_vals(vals) for vals in vals_list]
        return super().create(vals_list)

    def write(self, vals):
        vals = dict(vals)
        if "task_id" in vals:
            vals = self._prepare_eta_vals(vals)
        elif "eta_covered_qty" in vals and "eta_uom_id" not in vals:
            task_ids = self.mapped("task_id").ids
            if len(task_ids) == 1 and task_ids[0]:
                vals["eta_uom_id"] = self._get_eta_uom_for_task(self.env["project.task"].browse(task_ids[0])).id
        return super().write(vals)

    @api.constrains("eta_covered_qty", "task_id")
    def _check_eta_covered_qty(self):
        for timesheet in self:
            if timesheet.eta_covered_qty < 0:
                raise ValidationError(_("ETA covered must be zero or greater."))
            if timesheet.eta_covered_qty and not timesheet.task_id:
                raise ValidationError(_("Please select a task before entering ETA covered."))
