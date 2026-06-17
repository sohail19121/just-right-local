from collections.abc import Iterable
from datetime import datetime, time
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.fields import Command, Domain
from odoo.exceptions import ValidationError


class FleetVehicleInsurance(models.Model):
    _name = "fleet.vehicle.insurance"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Fleet Vehicle Insurance"
    _order = "expiry_date asc, id desc"

    name = fields.Char(
        string="Insurance",
        compute="_compute_name",
        store=True,
    )
    active = fields.Boolean(default=True)
    vehicle_id = fields.Many2one(
        "fleet.vehicle",
        string="Vehicle",
        required=True,
        tracking=True,
        index=True,
        check_company=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="vehicle_id.company_id",
        store=True,
        readonly=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        related="company_id.currency_id",
        readonly=True,
    )
    driver_id = fields.Many2one(
        "res.partner",
        related="vehicle_id.driver_id",
        string="Driver",
        readonly=True,
    )
    insurer_id = fields.Many2one(
        "res.partner",
        string="Insurer",
        tracking=True,
    )
    policy_number = fields.Char(
        string="Policy Number",
        required=True,
        tracking=True,
        copy=False,
    )
    coverage_type = fields.Selection(
        [
            ("comprehensive", "Comprehensive"),
            ("third_party", "Third Party"),
            ("other", "Other"),
        ],
        string="Coverage Type",
        default="comprehensive",
        tracking=True,
    )
    start_date = fields.Date(
        string="Start Date",
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    expiry_date = fields.Date(
        string="Expiry Date",
        required=True,
        tracking=True,
    )
    premium_amount = fields.Monetary(
        string="Premium Amount",
        currency_field="currency_id",
        tracking=True,
    )
    coverage_amount = fields.Monetary(
        string="Coverage Amount",
        currency_field="currency_id",
        tracking=True,
    )
    state = fields.Selection(
        [
            ("upcoming", "Upcoming"),
            ("active", "Active"),
            ("expired", "Expired"),
        ],
        string="Status",
        compute="_compute_status_fields",
        search="_search_state",
    )
    days_left = fields.Integer(
        string="Days Left",
        compute="_compute_status_fields",
    )
    renewal_due = fields.Boolean(
        string="Renewal Due",
        compute="_compute_status_fields",
        search="_search_renewal_due",
    )
    notes = fields.Html(string="Notes")
    calendar_event_id = fields.Many2one(
        "calendar.event",
        string="Expiry Calendar Event",
        readonly=True,
        copy=False,
        ondelete="set null",
    )

    @api.depends("vehicle_id.name", "policy_number")
    def _compute_name(self):
        for record in self:
            vehicle_name = record.vehicle_id.display_name or _("Vehicle Insurance")
            if record.policy_number:
                record.name = f"{vehicle_name} - {record.policy_number}"
            else:
                record.name = vehicle_name

    @api.depends("start_date", "expiry_date")
    def _compute_status_fields(self):
        today = fields.Date.context_today(self)
        renewal_cutoff = today + relativedelta(days=30)
        for record in self:
            if not record.start_date or not record.expiry_date:
                record.state = "upcoming"
                record.days_left = 0
                record.renewal_due = False
                continue

            if record.expiry_date < today:
                record.state = "expired"
                record.days_left = 0
                record.renewal_due = False
                continue

            record.days_left = max((record.expiry_date - today).days, 0)
            if record.start_date > today:
                record.state = "upcoming"
                record.renewal_due = False
            else:
                record.state = "active"
                record.renewal_due = record.expiry_date <= renewal_cutoff

    @api.constrains("start_date", "expiry_date")
    def _check_dates(self):
        for record in self:
            if (
                record.start_date
                and record.expiry_date
                and record.expiry_date < record.start_date
            ):
                raise ValidationError(
                    _("The expiry date must be on or after the start date.")
                )

    @api.model
    def _get_state_domain(self, state_value):
        today = fields.Date.context_today(self)
        if state_value == "upcoming":
            return Domain("start_date", ">", today)
        if state_value == "active":
            return Domain.AND(
                [
                    Domain("start_date", "<=", today),
                    Domain("expiry_date", ">=", today),
                ]
            )
        if state_value == "expired":
            return Domain("expiry_date", "<", today)
        return Domain.FALSE


################################ Calender code #############################################
    @api.model
    def _search_state(self, operator, value):
        if operator not in ("=", "!=", "in", "not in"):
            return Domain.TRUE

        if operator in ("in", "not in"):
            if isinstance(value, Iterable) and not isinstance(value, (str, bytes)):
                values = list(value)
            else:
                values = [value]
        else:
            values = [value]

        valid_values = [
            item
            for item in values
            if isinstance(item, str) and item in {"upcoming", "active", "expired"}
        ]
        positive_domain = Domain.OR(
            [self._get_state_domain(item) for item in valid_values]
        ) if valid_values else Domain.FALSE

        if operator in ("!=", "not in"):
            return ~positive_domain
        return positive_domain

    @api.model
    def _search_renewal_due(self, operator, value):
        if operator not in ("=", "!="):
            return Domain.TRUE

        today = fields.Date.context_today(self)
        renewal_cutoff = today + relativedelta(days=30)
        due_domain = Domain.AND(
            [
                self._get_state_domain("active"),
                Domain("expiry_date", "<=", renewal_cutoff),
            ]
        )

        if operator == "=":
            return due_domain if value else ~due_domain
        return ~due_domain if value else due_domain

    def _get_calendar_alarm(self):
        alarm = self.env.ref(
            "fleet_vehicle_insurance.calendar_alarm_insurance_expiry_30_days",
            raise_if_not_found=False,
        )
        return alarm.sudo() if alarm else alarm

    def _get_calendar_user(self):
        self.ensure_one()
        return self.vehicle_id.manager_id or self.create_uid or self.env.user

    def _get_calendar_partners(self):
        self.ensure_one()
        partners = self.env["res.partner"]
        responsible_user = self._get_calendar_user()
        if responsible_user.partner_id:
            partners |= responsible_user.partner_id
        if self.driver_id:
            partners |= self.driver_id
        if self.create_uid.partner_id:
            partners |= self.create_uid.partner_id
        if not partners:
            partners |= self.env.user.partner_id
        return partners

    def _get_calendar_event_name(self):
        self.ensure_one()
        return _(
            "Insurance Expiry - %(vehicle)s - %(policy)s",
            vehicle=self.vehicle_id.display_name,
            policy=self.policy_number,
        )

    def _prepare_calendar_event_values(self):
        self.ensure_one()
        if not self.expiry_date:
            return False

        responsible_user = self._get_calendar_user()
        attendees = self._get_calendar_partners()
        alarm = self._get_calendar_alarm()

        expiry_start = datetime.combine(self.expiry_date, time(hour=9))
        expiry_stop = datetime.combine(self.expiry_date, time(hour=9, minute=30))
        insurer_name = self.insurer_id.display_name or _("Not Set")

        values = {
            "name": self._get_calendar_event_name(),
            "description": _(
                "Vehicle: %(vehicle)s<br/>Policy: %(policy)s<br/>Insurer: %(insurer)s<br/>Expiry Date: %(expiry)s",
                vehicle=self.vehicle_id.display_name,
                policy=self.policy_number,
                insurer=insurer_name,
                expiry=fields.Date.to_string(self.expiry_date),
            ),
            "start": expiry_start,
            "stop": expiry_stop,
            "allday": False,
            "user_id": responsible_user.id or self.env.user.id,
            "partner_ids": [Command.set(attendees.ids)],
            "privacy": "confidential",
            "show_as": "free",
            "active": self.active,
        }
        if alarm:
            values["alarm_ids"] = [Command.set(alarm.ids)]
        return values

    def _sync_calendar_event(self):
        calendar_event_model = self.env["calendar.event"].sudo().with_context(
            no_mail_to_attendees=True,
            skip_attendee_notification=True,
            skip_contact_description=True,
            mail_create_nolog=True,
            tracking_disable=True,
        )
        for record in self:
            values = record._prepare_calendar_event_values()
            if not values:
                if record.calendar_event_id:
                    record.calendar_event_id.sudo().unlink()
                    record.with_context(skip_insurance_calendar_sync=True).write(
                        {"calendar_event_id": False}
                    )
                continue

            if record.calendar_event_id:
                record.calendar_event_id.sudo().with_context(
                    no_mail_to_attendees=True,
                    skip_attendee_notification=True,
                    tracking_disable=True,
                ).write(values)
            else:
                event = calendar_event_model.create(values)
                record.with_context(skip_insurance_calendar_sync=True).write(
                    {"calendar_event_id": event.id}
                )

    @api.model
    def _sync_all_calendar_events(self):
        self.with_context(active_test=False).search([])._sync_calendar_event()
        return True

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        if not self.env.context.get("skip_insurance_calendar_sync"):
            records._sync_calendar_event()
        return records

    def write(self, vals):
        result = super().write(vals)
        if not self.env.context.get("skip_insurance_calendar_sync"):
            self._sync_calendar_event()
        return result

    def unlink(self):
        calendar_events = self.mapped("calendar_event_id")
        result = super().unlink()
        if calendar_events:
            calendar_events.sudo().with_context(
                no_mail_to_attendees=True,
                skip_attendee_notification=True,
                tracking_disable=True,
            ).unlink()
        return result
