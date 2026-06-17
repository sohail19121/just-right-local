from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    # Bank Details
    bank_name = fields.Char(string="Bank Name")
    bank_account_number = fields.Char(string="Account Number")
    bank_iban = fields.Char(string="IBAN")
    bank_swift = fields.Char(string="SWIFT Code")
    bank_branch = fields.Char(string="Branch")
    bank_address = fields.Text(string="Bank Address")
    bank_phone = fields.Char(string="Bank Phone")
