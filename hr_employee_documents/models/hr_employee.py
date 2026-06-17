from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    employee_document_ids = fields.One2many(
        "hr.employee.document",
        "employee_id",
        string="Documents",
    )
    
