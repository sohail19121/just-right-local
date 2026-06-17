from odoo import api, fields, models


class FleetVehicleFuelLog(models.Model):
    _name = "fleet.vehicle.fuel.log"
    _description = "Fuel log for a vehicle"
    _order = "date desc, id desc"

    name = fields.Char(
        compute="_compute_fuel_log_name",
        store=True,
    )
    date = fields.Date(
        string="Date",
        default=fields.Date.context_today,
        required=True,
    )
    vehicle_id = fields.Many2one(
        "fleet.vehicle",
        string="Vehicle",
        required=True,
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
        string="Driver",
        compute="_compute_driver_id",
        readonly=False,
        store=True,
    )
    fuel_type = fields.Selection(
        related="vehicle_id.fuel_type",
        string="Fuel Type",
        readonly=True,
        store=True,
    )
    quantity = fields.Float(
        string="Fuel Quantity",
        required=True,
    )
    fuel_unit = fields.Selection(
        [
            ("liter", "Liters"),
            ("gallon", "Gallons"),
        ],
        string="Unit",
        default="liter",
        required=True,
    )
    amount = fields.Monetary(
        string="Amount",
        currency_field="currency_id",
    )
    odometer = fields.Float(
        string="Odometer",
        help="Odometer value at the time of this fuel entry.",
    )
    fuel_image = fields.Image(
        string="Fuel Image",
        help="Upload the fuel receipt or fuel meter image.",
    )
    notes = fields.Text(string="Notes")

    @api.depends("vehicle_id", "date")
    def _compute_fuel_log_name(self):
        for record in self:
            name = record.vehicle_id.name
            if not name:
                name = str(record.date)
            elif record.date:
                name += " / " + str(record.date)
            record.name = name

    @api.depends("vehicle_id")
    def _compute_driver_id(self):
        for record in self:
            if not record.driver_id:
                record.driver_id = record.vehicle_id.driver_id
