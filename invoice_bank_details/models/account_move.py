from odoo import api, fields, models


class AccountMove(models.Model):
    _inherit = 'account.move'

    invoice_bank_account_ids = fields.Many2many(
        comodel_name='company.bank.account',
        relation='account_move_company_bank_account_rel',
        column1='move_id',
        column2='bank_account_id',
        string='Bank Accounts to Print',
        compute='_compute_invoice_bank_account_ids',
        store=True,
        readonly=False,
        precompute=True,
        domain="[('company_id', '=', company_id)]",
        help="Bank account(s) printed on the invoice PDF. Automatically "
             "pre-filled with the company accounts that match the invoice "
             "currency. You can add or remove accounts manually.",
    )

    @api.depends('currency_id', 'company_id', 'move_type')
    def _compute_invoice_bank_account_ids(self):
        BankAccount = self.env['company.bank.account']
        for move in self:
            # Only relevant for customer invoices / credit notes.
            if move.is_sale_document(include_receipts=True) and move.currency_id:
                move.invoice_bank_account_ids = BankAccount.search([
                    ('company_id', '=', move.company_id.id),
                    ('currency_id', '=', move.currency_id.id),
                ])
            else:
                move.invoice_bank_account_ids = [fields.Command.clear()]
