# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Account Invoice Trade Type",
    "version": "19.0.1.0.0",
    "summary": "Adds Export and Local selection on invoices",
    "category": "Accounting/Accounting",
    "author": "OpenAI",
    "website": "https://www.odoo.com",
    "license": "LGPL-3",
    "depends": ["account"],
    "data": [
        "views/account_move_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
