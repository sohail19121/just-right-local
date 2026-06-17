{
    "name": "Advanced Audit & Compliance System",
    "version": "19.0.1.0.0",
    "category": "Productivity",
    "summary": "Manage policies, controls, reviews, and compliance findings",
    "description": """
        Starter application for audit and compliance operations in Odoo.

        Features:
        - Manage audit and compliance policies
        - Track policy controls and control owners
        - Run review cycles with responsible auditors
        - Register findings, severity, remediation owner, and due dates
    """,
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["mail"],
    "data": [
        "security/audit_compliance_security.xml",
        "security/ir.model.access.csv",
        "views/audit_compliance_views.xml",
    ],
    "installable": True,
    "application": True,
    "auto_install": False,
}
