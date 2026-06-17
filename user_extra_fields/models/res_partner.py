from odoo import fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    whatsapp_number = fields.Char(string='WhatsApp Number')
    fax_no = fields.Char(string='Fax No.')
    shipping_term = fields.Char(string='Shipping Term')
