{
    "name": "Sale Customer Bulk Mail",
    "version": "19.0.1.0.0",
    "summary": "Send a custom email to all customers from the Sales app",
    "category": "Sales",
    "author": "OpenAI",
    "license": "LGPL-3",
    "depends": [
        "sale_management",
        "mail",
    ],
    "data": [
        "security/ir.model.access.csv",
        "views/sale_customer_bulk_mail_views.xml",
        "views/sale_customer_bulk_mail_history_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
