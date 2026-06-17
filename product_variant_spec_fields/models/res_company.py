from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    invoice_bank_account_ids = fields.One2many(
        comodel_name='company.bank.account',
        inverse_name='company_id',
        string='Invoice Bank Accounts',
    )
