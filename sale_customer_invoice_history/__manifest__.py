# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Sale Customer Invoice History",
    "version": "19.0.1.0.0",
    "summary": "Shows previous customer invoices from the sale order form",
    "category": "Sales",
    "author": "OpenAI",
    "website": "https://www.odoo.com",
    "license": "LGPL-3",
    "depends": [
        "sale_management",
        "account",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/sale_order_views.xml",
        "wizard/sale_customer_invoice_history_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
