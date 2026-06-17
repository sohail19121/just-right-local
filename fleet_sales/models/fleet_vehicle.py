from odoo import api, fields, models


class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    sale_order_ids = fields.One2many(
        'sale.order',
        'fleet_vehicle_id',
        string='Sale Orders',
    )
    sale_order_count = fields.Integer(
        string='Sale Orders',
        compute='_compute_sale_tracking_metrics',
    )
    total_sale_amount = fields.Monetary(
        string='Sale Amount',
        currency_field='currency_id',
        compute='_compute_sale_tracking_metrics',
    )
    delivery_picking_ids = fields.Many2many(
        'stock.picking',
        string='Delivery Orders',
        compute='_compute_sale_tracking_metrics',
    )
    recent_sale_order_ids = fields.Many2many(
        'sale.order',
        string='Recent Sale Orders',
        compute='_compute_sale_tracking_metrics',
    )
    recent_delivery_picking_ids = fields.Many2many(
        'stock.picking',
        string='Recent Delivery Orders',
        compute='_compute_sale_tracking_metrics',
    )
    delivery_count = fields.Integer(
        string='Deliveries',
        compute='_compute_sale_tracking_metrics',
    )
    delivered_count = fields.Integer(
        string='Delivered',
        compute='_compute_sale_tracking_metrics',
    )
    pending_delivery_count = fields.Integer(
        string='Pending Deliveries',
        compute='_compute_sale_tracking_metrics',
    )
    last_delivery_date = fields.Datetime(
        string='Last Delivery Date',
        compute='_compute_sale_tracking_metrics',
    )

    @api.depends(
        'sale_order_ids',
        'sale_order_ids.amount_total',
        'sale_order_ids.picking_ids',
        'sale_order_ids.picking_ids.state',
        'sale_order_ids.picking_ids.date_done',
    )
    def _compute_sale_tracking_metrics(self):
        Picking = self.env['stock.picking']
        SaleOrder = self.env['sale.order']
        for vehicle in self:
            sale_orders = vehicle.sale_order_ids
            pickings = Picking.search([
                ('sale_id.fleet_vehicle_id', '=', vehicle.id),
                ('picking_type_code', '=', 'outgoing'),
            ])
            recent_sale_orders = SaleOrder.search(
                [('fleet_vehicle_id', '=', vehicle.id)],
                order='date_order desc, id desc',
                limit=20,
            )
            recent_pickings = Picking.search(
                [
                    ('sale_id.fleet_vehicle_id', '=', vehicle.id),
                    ('picking_type_code', '=', 'outgoing'),
                ],
                order='scheduled_date desc, id desc',
                limit=20,
            )
            done_pickings = pickings.filtered(lambda p: p.state == 'done')
            pending_pickings = pickings.filtered(lambda p: p.state not in ('done', 'cancel'))

            vehicle.sale_order_count = len(sale_orders)
            vehicle.total_sale_amount = sum(sale_orders.mapped('amount_total'))
            vehicle.delivery_picking_ids = pickings
            vehicle.recent_sale_order_ids = recent_sale_orders
            vehicle.recent_delivery_picking_ids = recent_pickings
            vehicle.delivery_count = len(pickings)
            vehicle.delivered_count = len(done_pickings)
            vehicle.pending_delivery_count = len(pending_pickings)
            vehicle.last_delivery_date = max(done_pickings.mapped('date_done')) if done_pickings else False

    def action_view_sale_orders(self):
        self.ensure_one()
        action = self.env.ref('sale.action_orders').read()[0]
        action['domain'] = [('fleet_vehicle_id', '=', self.id)]
        action['context'] = {'default_fleet_vehicle_id': self.id}
        return action

    def action_view_deliveries(self):
        self.ensure_one()
        action = self.env.ref('stock.action_picking_tree_outgoing').read()[0]
        action['domain'] = [('sale_id.fleet_vehicle_id', '=', self.id)]
        action['context'] = {
            'search_default_delivery': 1,
            'restricted_picking_type_code': 'outgoing',
        }
        return action

    def action_open_tracking_center(self):
        self.ensure_one()
        action = self.env.ref('stock.action_picking_tree_outgoing').read()[0]
        action['name'] = 'Fleet Tracking Center'
        action['domain'] = [('sale_id.fleet_vehicle_id', '=', self.id)]
        action['context'] = {
            'search_default_delivery': 1,
            'restricted_picking_type_code': 'outgoing',
            'group_by': 'picking_type_id',
        }
        return action
