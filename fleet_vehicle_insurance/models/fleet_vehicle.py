from odoo import api, fields, models


class FleetVehicle(models.Model):
    _inherit = "fleet.vehicle"

    write_off_date = fields.Date(string="Mulkiya Date")
    fuel_log_ids = fields.One2many(
        "fleet.vehicle.fuel.log",
        "vehicle_id",
        string="Fuel Logs",
    )
    fuel_log_count = fields.Integer(
        string="Fuel Logs",
        compute="_compute_fuel_log_count",
    )
    insurance_ids = fields.One2many(
        "fleet.vehicle.insurance",
        "vehicle_id",
        string="Insurance Policies",
    )
    insurance_count = fields.Integer(
        string="Insurance Policies",
        compute="_compute_insurance_count",
    )

    @api.depends("insurance_ids", "insurance_ids.active")
    def _compute_insurance_count(self):
        grouped_data = self.env["fleet.vehicle.insurance"].read_group(
            [("vehicle_id", "in", self.ids)],
            ["vehicle_id"],
            ["vehicle_id"],
        )
        count_by_vehicle = {
            item["vehicle_id"][0]: item["vehicle_id_count"]
            for item in grouped_data
        }
        for vehicle in self:
            vehicle.insurance_count = count_by_vehicle.get(vehicle.id, 0)

    @api.depends("fuel_log_ids")
    def _compute_fuel_log_count(self):
        grouped_data = self.env["fleet.vehicle.fuel.log"].read_group(
            [("vehicle_id", "in", self.ids)],
            ["vehicle_id"],
            ["vehicle_id"],
        )
        count_by_vehicle = {
            item["vehicle_id"][0]: item["vehicle_id_count"]
            for item in grouped_data
        }
        for vehicle in self:
            vehicle.fuel_log_count = count_by_vehicle.get(vehicle.id, 0)

    def action_view_insurance_policies(self):
        self.ensure_one()
        action = self.env.ref(
            "fleet_vehicle_insurance.fleet_vehicle_insurance_action"
        ).read()[0]
        action["domain"] = [("vehicle_id", "=", self.id)]
        action["context"] = {
            "default_vehicle_id": self.id,
            "search_default_active_policies": 1,
        }
        return action

    def action_view_fuel_logs(self):
        self.ensure_one()
        action = self.env.ref(
            "fleet_vehicle_insurance.fleet_vehicle_fuel_log_action"
        ).read()[0]
        action["domain"] = [("vehicle_id", "=", self.id)]
        action["context"] = {"default_vehicle_id": self.id}
        return action
