{
    "name": "Fleet Vehicle Insurance",
    "version": "19.0.1.0.0",
    "category": "Fleet",
    "summary": "Track vehicle insurance policies and uploaded documents",
    "description": """
        Adds vehicle insurance tracking in Fleet:
        - Smart button on vehicles for insurance records
        - Insurance status tracking with expiry visibility
        - Upload and preview insurance files from the chatter
    """,
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["calendar", "fleet", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "data/fleet_vehicle_insurance_data.xml",
        "views/fleet_vehicle_fuel_log_views.xml",
        "views/fleet_vehicle_insurance_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
