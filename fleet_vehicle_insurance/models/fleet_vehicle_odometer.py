from odoo import fields, models


class FleetVehicleOdometer(models.Model):
    _inherit = "fleet.vehicle.odometer"

    odometer_day_start_image = fields.Image(
        string="Odometer Day Start Image",
        help="Upload the odometer photo taken at the start of the day.",
    )
    odometer_day_end_image = fields.Image(
        string="Odometer Day End Image",
        help="Upload the odometer photo taken at the end of the day.",
    )
