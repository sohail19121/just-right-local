{
    "name": "CRM Lead Stage Master Email",
    "version": "19.0.1.0.0",
    "category": "CRM",
    "summary": "Dedicated lead stage master with dynamic stage email",
    "description": """
        Adds a separate Lead Stage Master and stage-wise email automation for leads.
    """,
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["crm", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "views/lead_stage_master_views.xml",
        "views/crm_lead_views.xml"
    ],
    "installable": True,
    "application": False,
    "auto_install": False
}
