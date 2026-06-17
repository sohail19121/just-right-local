from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class HrEmployeeDocument(models.Model):
    _name = "hr.employee.document"
    _description = "Employee Document"
    _order = "sequence, id desc"

    sequence = fields.Integer(default=10)
    employee_id = fields.Many2one(
        "hr.employee",
        string="Employee",
        required=True,
        ondelete="cascade",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="employee_id.company_id",
        store=True,
        readonly=True,
    )
    name = fields.Char(
        string="Document Name",
        required=True,
    )
    document_type = fields.Selection(
        [
            ("identification", "Identification"),
            ("passport", "Passport"),
            ("visa", "Visa"),
            ("license", "License"),
            ("certificate", "Certificate"),
            ("contract", "Contract"),
            ("other", "Other"),
        ],
        string="Document Type",
        default="other",
        required=True,
    )
    document_number = fields.Char(string="Document Number")
    issue_date = fields.Date(string="Issue Date")
    expiry_date = fields.Date(string="Expiry Date")
    attachment_ids = fields.Many2many(
        "ir.attachment",
        string="Attachments",
        help="Upload one or more files for this document.",
        copy=False,
    )
    note = fields.Text(string="Notes")

    @api.constrains("issue_date", "expiry_date")
    def _check_document_dates(self):
        for record in self:
            if (
                record.issue_date
                and record.expiry_date
                and record.expiry_date < record.issue_date
            ):
                raise ValidationError(
                    _("The expiry date must be on or after the issue date.")
                )
