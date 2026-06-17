from odoo import  api, fields, models,_
from odoo.exceptions import UserError, ValidationError 


class PortalShipment(models.Model):
    
    _name='portal.shipment'
    _inherit = ["mail.thread", "mail.activity.mixin"]

    
    name = fields.Char(
        string="Shipment Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
        index=True,
        tracking=True,
        help="Refrence No. For The Record Tracking "
    )
    partner_id=fields.Many2one('res.partner' , string="Customer", required=True, tracking=True, index=True)
    shipment_type = fields.Selection(
        [
            ('import_air', 'Import - Air'),
            ('import_land', 'Import - Land'),
            ('import_sea', 'Import - Sea'),
            ('export_air', 'Export - Air'),
            ('export_land', 'Export - Land'),
            ('export_sea', 'Export - Sea'),
        ],
        string="Shipment Type",
        required=True,
        tracking=True,
        index=True,
    )
    container_number = fields.Char(string="Container Number" , tracking=True)
    vessel_name = fields.Char(string="Vessel Name" , tracking=True)
    
    
    
    