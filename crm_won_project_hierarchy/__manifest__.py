{
    "name": "CRM Won Project Hierarchy",
    "version": "19.0.1.0.0",
    "category": "CRM",
    "summary": "Create parent and sub-projects from won opportunities with vendor mapping",
    "description": """
        Automates project creation from won opportunities:
        - Creates a parent project when an opportunity is marked Won
        - Creates sub-projects from planned phases
        - Attaches vendors to each sub-project
        - Links CRM and projects through smart buttons
    """,
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["crm", "project"],
    "data": [
        "security/ir.model.access.csv",
        "views/crm_lead_views.xml",
        "views/project_project_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
