from odoo import api, fields, models


class CompanyBankAccount(models.Model):
    """Company-owned bank account used purely for display on printed invoices.

    Kept separate from ``res.partner.bank`` on purpose so that adding/printing
    bank accounts here never affects standard payment registration or bank
    reconciliation.
    """

    _name = 'company.bank.account'
    _description = 'Company Bank Account (Invoice Printing)'
    _order = 'sequence, id'

    name = fields.Char(
        string='Label',
        compute='_compute_name',
        store=True,
    )
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        index=True,
        default=lambda self: self.env.company,
    )
    bank_name = fields.Char(string='Bank Name', required=True)
    acc_holder_name = fields.Char(string='Account Holder', required=True)
    acc_number = fields.Char(string='Account Number', required=True)
    iban = fields.Char(string='IBAN')
    swift_bic = fields.Char(string='SWIFT/BIC Code')
    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        required=True,
        default=lambda self: self.env.company.currency_id.id,
    )

    @api.depends('bank_name', 'currency_id', 'acc_number')
    def _compute_name(self):
        for rec in self:
            parts = [p for p in (rec.bank_name, rec.currency_id.name, rec.acc_number) if p]
            rec.name = ' - '.join(parts) or 'Bank Account'
