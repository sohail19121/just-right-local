{
    "name": "Employee Documents",
    "version": "19.0.1.0.0",
    "category": "Human Resources",
    "summary": "Manage multiple employee documents with attachments",
    "description": """
        Adds a Documents page on employees where HR can:
        - Add multiple employee documents
        - Track document details and dates
        - Upload one or more attachments for each document
    """,
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["hr"],
    "data": [
        "security/ir.model.access.csv",
        "views/hr_employee_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
