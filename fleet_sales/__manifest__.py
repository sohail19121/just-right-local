{
    "name": "Fleet Sales Link",
    "version": "19.0.1.0.0",
    "category": "Sales",
    "summary": "Link sales orders and deliveries with fleet vehicles",
    "description": """
        Adds Fleet integration in Sales flow:
        - Assign fleet vehicles on sale orders
        - Track linked sale orders and deliveries on vehicles
        - Open related vehicle, sales, and delivery records from smart buttons
    """,
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["sale", "sale_stock", "fleet"],
    "data": [
        "views/sale_order_view.xml",
        "views/sale_order_search_view.xml",
        "views/fleet_vehicle_view.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
