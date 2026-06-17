from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    fleet_vehicle_id = fields.Many2one(
        'fleet.vehicle',
        string='Fleet Vehicle',
        tracking=True,
        help='Vehicle assigned to handle delivery/execution for this order.',
    )
    fleet_driver_id = fields.Many2one(
        'res.partner',
        string='Driver',
        related='fleet_vehicle_id.driver_id',
        readonly=True,
    )
    fleet_license_plate = fields.Char(
        string='License Plate',
        related='fleet_vehicle_id.license_plate',
        readonly=True,
    )

    def action_open_fleet_vehicle(self):
        self.ensure_one()
        if not self.fleet_vehicle_id:
            return False
        return {
            'type': 'ir.actions.act_window',
            'name': 'Fleet Vehicle',
            'res_model': 'fleet.vehicle',
            'view_mode': 'form',
            'res_id': self.fleet_vehicle_id.id,
            'target': 'current',
        }
