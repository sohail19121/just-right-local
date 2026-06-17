{
    'name': 'Invoice Bank Details (Currency Based)',
    'version': '19.0.1.0.0',
    'summary': 'Print company bank accounts on invoices, filtered by invoice currency.',
    'description': """
Invoice Bank Details
====================
Adds a dedicated company-owned bank account model and lets users pick which
bank account(s) are printed on a customer invoice. Accounts are automatically
pre-selected based on the invoice currency, while remaining fully editable.

This module intentionally uses a separate model (company.bank.account) instead
of res.partner.bank so that it never interferes with Odoo's standard payment
registration / reconciliation flows.
""",
    'category': 'Accounting/Accounting',
    'author': 'Custom',
    'license': 'LGPL-3',
    'depends': ['account'],
    'data': [
        'security/ir.model.access.csv',
        'security/company_bank_account_security.xml',
        'views/company_bank_account_views.xml',
        'views/res_company_views.xml',
        'views/account_move_views.xml',
        'report/invoice_bank_details_report.xml',
    ],
    'demo': [
        'demo/company_bank_account_demo.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}
