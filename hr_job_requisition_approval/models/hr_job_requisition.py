from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import html_escape


class HrJobRequisition(models.Model):
    _name = "hr.job.requisition"
    _description = "Job Requisition"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "create_date desc, id desc"
    _check_company_auto = True

    name = fields.Char(
        string="Requisition Reference",
        required=True,
        default=lambda self: _("New"),
        readonly=True,
        copy=False,
        index=True,
        tracking=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("manager_approval", "Manager Approval"),
            ("hr_approval", "HR Approval"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        default="draft",
        required=True,
        tracking=True,
        copy=False,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Department",
        required=True,
        tracking=True,
        check_company=True,
    )
    requested_by_id = fields.Many2one(
        "res.users",
        string="Requested By",
        required=True,
        default=lambda self: self.env.user,
        tracking=True,
    )
    manager_user_id = fields.Many2one(
        "res.users",
        string="Manager Approver",
        required=True,
        tracking=True,
    )
    hr_recruiter_id = fields.Many2one(
        "res.users",
        string="HR Responsible",
        tracking=True,
        domain="[('share', '=', False)]",
    )
    requested_job_title = fields.Char(string="Requested Job Title", required=True, tracking=True)
    job_id = fields.Many2one(
        "hr.job",
        string="Job Position",
        tracking=True,
        check_company=True,
    )
    requested_positions = fields.Integer(
        string="Positions Needed",
        required=True,
        default=1,
        tracking=True,
    )
    date_needed = fields.Date(string="Target Hiring Date", tracking=True)
    reason = fields.Text(string="Business Justification")
    rejection_reason = fields.Text(string="Rejection Reason")
    submission_date = fields.Datetime(string="Submitted On", readonly=True, copy=False)
    manager_approval_date = fields.Datetime(string="Manager Approved On", readonly=True, copy=False)
    manager_approved_by_id = fields.Many2one("res.users", string="Manager Approved By", readonly=True, copy=False)
    hr_approval_date = fields.Datetime(string="HR Approved On", readonly=True, copy=False)
    hr_approved_by_id = fields.Many2one("res.users", string="HR Approved By", readonly=True, copy=False)

    _requested_positions_positive = models.Constraint(
        "CHECK (requested_positions > 0)",
        "Positions Needed must be greater than zero.",
    )

    @api.model
    def _prepare_values_from_job(self, job):
        values = {
            "requested_job_title": job.name,
            "company_id": job.company_id.id or self.env.company.id,
        }
        if job.department_id:
            values["department_id"] = job.department_id.id
            if job.department_id.manager_id.user_id:
                values["manager_user_id"] = job.department_id.manager_id.user_id.id
        if job.user_id:
            values["hr_recruiter_id"] = job.user_id.id
        return values

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("job_id"):
                job = self.env["hr.job"].browse(vals["job_id"])
                if job.exists():
                    vals.update(self._prepare_values_from_job(job))
            if not vals.get("name") or vals.get("name") in ("/", _("New")):
                company_id = vals.get("company_id") or self.env.company.id
                company = self.env["res.company"].browse(company_id)
                vals["name"] = (
                    self.env["ir.sequence"]
                    .with_company(company)
                    .next_by_code("hr.job.requisition")
                    or _("New")
                )
        return super().create(vals_list)

    def _update_job_recruitment_count(self, job, delta):
        if not job or not delta:
            return
        new_count = max((job.no_of_recruitment or 0) + delta, 0)
        job.sudo().write({"no_of_recruitment": new_count})

    def write(self, vals):
        approved_snapshot = {}
        if "requested_positions" in vals or "job_id" in vals:
            approved_snapshot = {
                requisition.id: {
                    "job": requisition.job_id,
                    "requested_positions": requisition.requested_positions,
                }
                for requisition in self.filtered(lambda rec: rec.state == "approved")
            }

        if vals.get("job_id"):
            job = self.env["hr.job"].browse(vals["job_id"])
            if job.exists():
                vals.update(self._prepare_values_from_job(job))
        result = super().write(vals)

        if approved_snapshot:
            for requisition in self.browse(approved_snapshot.keys()):
                old_data = approved_snapshot[requisition.id]
                old_job = old_data["job"]
                old_positions = old_data["requested_positions"]

                if requisition.state != "approved":
                    requisition._update_job_recruitment_count(old_job, -old_positions)
                    continue

                new_job = requisition.job_id
                new_positions = requisition.requested_positions
                if old_job == new_job:
                    requisition._update_job_recruitment_count(new_job, new_positions - old_positions)
                else:
                    requisition._update_job_recruitment_count(old_job, -old_positions)
                    requisition._update_job_recruitment_count(new_job, new_positions)

        return result

    @api.onchange("department_id")
    def _onchange_department_id(self):
        if self.department_id and self.department_id.manager_id and self.department_id.manager_id.user_id:
            self.manager_user_id = self.department_id.manager_id.user_id

    @api.onchange("job_id")
    def _onchange_job_id(self):
        if self.job_id:
            self.update(self._prepare_values_from_job(self.job_id))

    @api.constrains("job_id", "department_id")
    def _check_job_department_consistency(self):
        for requisition in self:
            if (
                requisition.job_id
                and requisition.job_id.department_id
                and requisition.department_id
                and requisition.job_id.department_id != requisition.department_id
            ):
                raise ValidationError(_("Department must match the selected job position's department."))

    @api.constrains("job_id", "requested_job_title")
    def _check_job_title_consistency(self):
        for requisition in self.filtered("job_id"):
            if requisition.requested_job_title != requisition.job_id.name:
                raise ValidationError(
                    _("Requested Job Title must match the selected existing Job Position.")
                )

    def _get_hr_users(self):
        self.ensure_one()
        users = self.env["res.users"]
        hr_user_group = self.env.ref("hr_recruitment.group_hr_recruitment_user", raise_if_not_found=False)
        hr_manager_group = self.env.ref("hr_recruitment.group_hr_recruitment_manager", raise_if_not_found=False)
        if hr_user_group:
            users |= hr_user_group.user_ids
        if hr_manager_group:
            users |= hr_manager_group.user_ids
        if self.hr_recruiter_id:
            users |= self.hr_recruiter_id
        if self.company_id:
            users = users.filtered(lambda user: self.company_id in user.company_ids)
        return users.filtered(lambda user: user.active and not user.share)

    def _notify_users(self, users, subject, body):
        self.ensure_one()
        partner_ids = users.mapped("partner_id").ids
        if partner_ids:
            self.message_notify(
                subject=subject,
                body=body,
                partner_ids=partner_ids,
                subtype_xmlid="mail.mt_note",
            )

    def _schedule_todo_for_users(self, users, summary, note):
        self.ensure_one()
        users = users.filtered(lambda user: user.active)
        if not users:
            return
        existing_user_ids = set(
            self.activity_ids.filtered(
                lambda activity:
                activity.activity_type_id == self.env.ref("mail.mail_activity_data_todo")
                and activity.user_id in users
            ).mapped("user_id").ids
        )
        for user in users:
            if user.id in existing_user_ids:
                continue
            self.activity_schedule(
                "mail.mail_activity_data_todo",
                user_id=user.id,
                summary=summary,
                note=note,
            )

    def _clear_todo_activities(self):
        for requisition in self:
            requisition.activity_unlink(["mail.mail_activity_data_todo"], only_automated=False)

    def _check_manager_approval_rights(self):
        self.ensure_one()
        if (
            self.env.user != self.manager_user_id
            and not self.env.user.has_group("hr_recruitment.group_hr_recruitment_manager")
        ):
            raise UserError(_("Only the assigned manager approver can approve this requisition at manager level."))

    def _check_hr_approval_rights(self):
        self.ensure_one()
        if (
            not self.env.user.has_group("hr_recruitment.group_hr_recruitment_user")
            and not self.env.user.has_group("hr_recruitment.group_hr_recruitment_manager")
            and self.env.user != self.hr_recruiter_id
        ):
            raise UserError(_("Only HR officers, HR administrators, or the assigned HR responsible can approve this requisition."))

    def _apply_recruitment_demand(self):
        self.ensure_one()
        if self.job_id:
            self.job_id.sudo().write({
                "no_of_recruitment": self.job_id.no_of_recruitment + self.requested_positions,
                "active": True,
            })
            return self.job_id

        job_values = {
            "name": self.requested_job_title,
            "department_id": self.department_id.id,
            "company_id": self.company_id.id,
            "user_id": (self.hr_recruiter_id or self.manager_user_id or self.requested_by_id).id,
            "no_of_recruitment": self.requested_positions,
            "description": self.reason,
            "active": True,
        }
        created_job = self.env["hr.job"].sudo().create(job_values)
        self.sudo().with_context(tracking_disable=True, mail_notrack=True).write({"job_id": created_job.id})
        return created_job

    def action_submit_for_approval(self):
        for requisition in self:
            if requisition.state != "draft":
                continue
            if not requisition.manager_user_id:
                raise UserError(_("Please set a manager approver before submitting the requisition."))

            requisition.with_context(tracking_disable=True, mail_notrack=True).write({
                "state": "manager_approval",
                "submission_date": fields.Datetime.now(),
                "rejection_reason": False,
            })
            requisition._clear_todo_activities()

            hr_users = requisition._get_hr_users()
            manager_users = requisition.manager_user_id
            recipients = manager_users | hr_users

            body = _(
                "<p>A job requisition has been submitted for approval.</p>"
                "<p><b>Department:</b> %(department)s<br/>"
                "<b>Job Title:</b> %(job)s<br/>"
                "<b>Positions Needed:</b> %(positions)s<br/>"
                "<b>Requested By:</b> %(requester)s</p>",
                department=html_escape(requisition.department_id.display_name),
                job=html_escape(requisition.requested_job_title),
                positions=requisition.requested_positions,
                requester=html_escape(requisition.requested_by_id.display_name),
            )
            requisition._notify_users(
                recipients,
                subject=_("Job Requisition Submitted: %(name)s", name=requisition.name),
                body=body,
            )
            requisition._schedule_todo_for_users(
                recipients,
                summary=_("Review job requisition"),
                note=_("Requisition %(name)s is awaiting manager-level approval.", name=requisition.name),
            )
        return True

    def action_manager_approve(self):
        for requisition in self:
            if requisition.state != "manager_approval":
                continue
            requisition._check_manager_approval_rights()

            requisition.with_context(tracking_disable=True, mail_notrack=True).write({
                "state": "hr_approval",
                "manager_approval_date": fields.Datetime.now(),
                "manager_approved_by_id": self.env.user.id,
            })
            requisition._clear_todo_activities()

            hr_users = requisition._get_hr_users()
            body = _(
                "<p>Manager approval has been completed for this requisition.</p>"
                "<p><b>Requisition:</b> %(name)s<br/>"
                "<b>Department:</b> %(department)s<br/>"
                "<b>Positions Needed:</b> %(positions)s</p>",
                name=html_escape(requisition.name),
                department=html_escape(requisition.department_id.display_name),
                positions=requisition.requested_positions,
            )
            requisition._notify_users(
                hr_users,
                subject=_("HR Approval Needed: %(name)s", name=requisition.name),
                body=body,
            )
            requisition._schedule_todo_for_users(
                hr_users,
                summary=_("HR approval required"),
                note=_("Requisition %(name)s is awaiting HR approval.", name=requisition.name),
            )
        return True

    def action_hr_approve(self):
        for requisition in self:
            if requisition.state != "hr_approval":
                continue
            requisition._check_hr_approval_rights()

            job = requisition._apply_recruitment_demand()
            requisition.with_context(tracking_disable=True, mail_notrack=True).write({
                "state": "approved",
                "hr_approval_date": fields.Datetime.now(),
                "hr_approved_by_id": self.env.user.id,
            })
            requisition._clear_todo_activities()

            recipients = requisition.requested_by_id | requisition.manager_user_id | requisition._get_hr_users()
            body = _(
                "<p>This requisition has been fully approved.</p>"
                "<p><b>Job Position:</b> %(job)s<br/>"
                "<b>Positions Added:</b> %(positions)s</p>",
                job=html_escape(job.display_name),
                positions=requisition.requested_positions,
            )
            requisition._notify_users(
                recipients,
                subject=_("Job Requisition Approved: %(name)s", name=requisition.name),
                body=body,
            )
        return True

    def action_reject(self):
        for requisition in self:
            if requisition.state not in ("manager_approval", "hr_approval"):
                continue
            if requisition.state == "manager_approval":
                requisition._check_manager_approval_rights()
            else:
                requisition._check_hr_approval_rights()
            if not requisition.rejection_reason:
                raise UserError(_("Please provide a rejection reason before rejecting."))

            requisition.with_context(tracking_disable=True, mail_notrack=True).write({"state": "rejected"})
            requisition._clear_todo_activities()

            recipients = requisition.requested_by_id | requisition.manager_user_id
            body = _(
                "<p>The requisition has been rejected.</p>"
                "<p><b>Reason:</b> %(reason)s</p>",
                reason=html_escape(requisition.rejection_reason),
            )
            requisition._notify_users(
                recipients,
                subject=_("Job Requisition Rejected: %(name)s", name=requisition.name),
                body=body,
            )
        return True

    def action_reset_to_draft(self):
        self.with_context(tracking_disable=True, mail_notrack=True).write({
            "state": "draft",
            "submission_date": False,
            "manager_approval_date": False,
            "manager_approved_by_id": False,
            "hr_approval_date": False,
            "hr_approved_by_id": False,
        })
        return True

    def action_view_job(self):
        self.ensure_one()
        if not self.job_id:
            return False
        return {
            "type": "ir.actions.act_window",
            "name": _("Job Position"),
            "res_model": "hr.job",
            "view_mode": "form",
            "res_id": self.job_id.id,
            "target": "current",
        }
