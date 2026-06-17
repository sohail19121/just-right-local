from collections import defaultdict

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import float_round


class ProjectTask(models.Model):
    _inherit = "project.task"

    eta_qty = fields.Float(string="ETA", tracking=True)
    eta_uom_id = fields.Many2one(
        "uom.uom",
        string="ETA UoM",
        default=lambda self: self._default_eta_uom(),
        tracking=True,
    )
    eta_covered_qty = fields.Float(
        string="ETA Covered",
        compute="_compute_eta_totals",
        store=True,
        compute_sudo=True,
    )
    eta_remaining_qty = fields.Float(
        string="ETA Remaining",
        compute="_compute_eta_totals",
        store=True,
        compute_sudo=True,
    )

    @api.model
    def _default_eta_uom(self):
        return self.env.company.project_time_mode_id or self.env.ref("uom.product_uom_hour")

    def _get_eta_uom(self):
        self.ensure_one()
        return self.eta_uom_id or self._default_eta_uom()

    @api.onchange("company_id")
    def _onchange_company_id_set_eta_uom(self):
        if not self.eta_uom_id:
            self.eta_uom_id = self._default_eta_uom()

    def _convert_eta_qty(self, qty, source_uom, target_uom):
        self.ensure_one()
        if not qty:
            return 0.0
        if not source_uom or not target_uom or source_uom == target_uom:
            return qty
        if source_uom._has_common_reference(target_uom):
            return source_uom._compute_quantity(
                qty,
                target_uom,
                round=False,
                raise_if_failure=False,
            )
        return 0.0

    @api.depends("eta_qty", "eta_uom_id", "timesheet_ids.eta_covered_qty", "timesheet_ids.eta_uom_id")
    def _compute_eta_totals(self):
        eta_by_task = defaultdict(float)
        new_tasks = self.filtered(lambda task: not task.id)
        existing_tasks = self - new_tasks

        for task in new_tasks:
            target_uom = task._get_eta_uom()
            covered_qty = 0.0
            for timesheet in task.timesheet_ids:
                source_uom = timesheet.eta_uom_id or target_uom
                covered_qty += task._convert_eta_qty(
                    timesheet.eta_covered_qty,
                    source_uom,
                    target_uom,
                )
            task.eta_covered_qty = float_round(covered_qty, precision_digits=2)
            task.eta_remaining_qty = float_round(task.eta_qty - task.eta_covered_qty, precision_digits=2)

        if not existing_tasks:
            return

        read_group_data = self.env["account.analytic.line"]._read_group(
            [("task_id", "in", existing_tasks.ids), ("eta_covered_qty", "!=", 0.0)],
            ["task_id", "eta_uom_id"],
            ["eta_covered_qty:sum"],
        )
        for task, uom, eta_covered_qty_sum in read_group_data:
            target_uom = task._get_eta_uom()
            source_uom = uom or target_uom
            eta_by_task[task.id] += task._convert_eta_qty(
                eta_covered_qty_sum,
                source_uom,
                target_uom,
            )

        for task in existing_tasks:
            task.eta_covered_qty = float_round(eta_by_task.get(task.id, 0.0), precision_digits=2)
            task.eta_remaining_qty = float_round(task.eta_qty - task.eta_covered_qty, precision_digits=2)

    @api.constrains("eta_qty")
    def _check_eta_qty(self):
        for task in self:
            if task.eta_qty < 0:
                raise ValidationError(_("ETA must be zero or greater."))

    @api.constrains("eta_uom_id", "timesheet_ids.eta_uom_id", "timesheet_ids.eta_covered_qty")
    def _check_eta_uom(self):
        for task in self:
            if not task.eta_uom_id:
                continue
            for timesheet in task.timesheet_ids.filtered(lambda line: line.eta_covered_qty and line.eta_uom_id):
                if not timesheet.eta_uom_id._has_common_reference(task.eta_uom_id):
                    raise ValidationError(
                        _("You cannot change the task ETA UoM to a different unit family while ETA covered entries already exist.")
                    )
