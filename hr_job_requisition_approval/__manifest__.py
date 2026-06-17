{
    "name": "HR Job Requisition Approval",
    "version": "19.0.1.0.0",
    "category": "Human Resources/Recruitment",
    "summary": "Approval workflow for job requisitions with HR and manager notifications",
    "description": """
        Adds a custom job requisition workflow:
        - Requisition request and staged approvals
        - Manager approval followed by HR approval
        - Notifications and activities for managers and HR officers
        - Automatic update of job recruitment demand after approval
    """,
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["hr_recruitment"],
    "data": [
        "data/hr_job_requisition_sequence.xml",
        "security/job_requisition_security.xml",
        "security/ir.model.access.csv",
        "views/hr_job_requisition_views.xml",
        "views/hr_job_views.xml",
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
}
