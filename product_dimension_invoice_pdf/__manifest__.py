# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Product Dimension Invoice PDF",
    "version": "19.0.1.0.0",
    "summary": "Adds product dimensions and bank details to invoices and proforma PDFs",
    "category": "Jr",
    "author": "CSl",
    "website": "https://www.odoo.com",
    "license": "LGPL-3",
    "depends": [
        "account",
        "l10n_gcc_invoice",
        "product",
        "sale",
        "stock",
    ],
    "data": [
        "data/module_category.xml",
        "views/company_views.xml",
        "views/product_views.xml",
        "views/account_move_views.xml",
        "views/account_payment_views.xml",
        "views/sale_order_views.xml",
      
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
