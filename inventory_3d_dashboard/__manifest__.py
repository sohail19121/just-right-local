{
    "name": "Inventory 3D Dashboard",
    "summary": "Live 3D inventory dashboard by Warehouse and Location",
    "version": "19.0.1.0.0",
    "category": "Inventory/Inventory",
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["stock", "web"],
    "data": [
        "security/ir.model.access.csv",
        "views/inventory_3d_dashboard_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "inventory_3d_dashboard/static/src/js/inventory_3d_dashboard.js",
            "inventory_3d_dashboard/static/src/xml/inventory_3d_dashboard.xml",
            "inventory_3d_dashboard/static/src/scss/inventory_3d_dashboard.scss",
        ],
    },
    "installable": True,
    "application": False,
}
