# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Jr Logistics",
    "category": "Just Right",
    "version": "19.0.1.2.6",
    "summary": "Customs audit, BOE, gatepass, and shipment operations management",
    "description": """
        Customs Logistics Manager
        =========================

        Operational suite for manufacturing and trading businesses that manage customs
        movements across JAFZA, UAE Mainland, and Korea. The module covers:

        * Customs audit logs and movement balances
        * Local gatepass monitoring and quantity variance control
        * Bill of Entry processing and customs valuation
        * Customer portal shipment visibility
        * Reporting and operational tools
        """,
                "author": "Mohd Sohail",
                "website": "https://www.cslforce.com",
                "license": "LGPL-3",
                "depends": [
                    "base",
                    "mail",
                    "account",
                    "stock",
                    "sale",
                    "sale_stock",
                    "purchase",
                    "purchase_stock",
                    "portal",
                    "web",
                    "web_map",
                    "product",
                    "uom",
                    "documents",
                ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "data/sequence_data.xml",
        "data/documents_folders_data.xml",
        "views/customs_audit_log_views.xml",
        "views/local_gatepass_views.xml",
        "views/boe_log_views.xml",
        "views/shipment_portal_views.xml",
        "views/menu_views.xml",
        "views/stock_location_intercompany_views.xml",
        "views/intercompany_transfer_views.xml",
        "views/intercompany_order_views.xml",
        "views/audit_movement_type_views.xml",
        "views/boe_type_views.xml",
        "views/gatepass_type_views.xml",
        "data/logistics_settings_cleanup.xml",
        "views/sale_purchase_logistics_views.xml",
        "views/stock_picking_logistics_views.xml",
        "views/logistics_charge_views.xml",
        "reports/customs_audit_report.xml",
        "reports/gatepass_report.xml",
        "reports/boe_report.xml",
        "reports/logistics_checklist_report.xml",
        "templates/portal_shipment_list.xml",
        "templates/portal_shipment_detail.xml",
    ],
    "images": [
        "static/description/icon.png",
    ],
    "installable": True,
    "application": True,
    "auto_install": False,
}
