{
    "name": "Project Task ETA UoM",
    "version": "19.0.1.0.0",
    "category": "Project",
    "summary": "Track task ETA with UoM and covered ETA from timesheets",
    "depends": ["project", "hr_timesheet", "uom"],
    "data": [
        "views/project_task_views.xml",
        "views/hr_timesheet_views.xml",
    ],
    "license": "LGPL-3",
    "installable": True,
    "application": False,
}
