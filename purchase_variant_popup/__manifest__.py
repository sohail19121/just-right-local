# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Purchase Variant Popup",
    "version": "19.0.1.0.0",
    "summary": "Adds a searchable purchase variant popup on purchase orders",
    "category": "Purchases",
    "author": "CSL",
    "website": "https://www.odoo.com",
    "license": "LGPL-3",
    "depends": [
        "purchase_product_matrix",
    ],
    "data": [],
    "assets": {
        "web.assets_backend": [
            "purchase_variant_popup/static/src/js/product_matrix_dialog.js",
            "purchase_variant_popup/static/src/scss/product_matrix_dialog.scss",
            "purchase_variant_popup/static/src/xml/product_matrix_dialog.xml",
        ],
    },
    "installable": True,
    "application": False,
    "auto_install": False,
}
