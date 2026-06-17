from odoo import fields, models


class SaleCustomerBulkMail(models.Model):
    _name = "sale.customer.bulk.mail"
    _description = "Sale Customer Bulk Mail"
    _order = "sent_on desc, id desc"
    _rec_name = "subject"

    subject = fields.Char(string="Subject", required=True, readonly=True)
    body_html = fields.Html(string="Message", required=True, readonly=True)
    sent_on = fields.Datetime(
        string="Sent On",
        default=fields.Datetime.now,
        required=True,
        readonly=True,
    )
    user_id = fields.Many2one(
        "res.users",
        string="Sent By",
        default=lambda self: self.env.user,
        required=True,
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
        readonly=True,
    )
    sender = fields.Char(string="Sender", readonly=True)
    customer_count = fields.Integer(string="Customers", readonly=True)
    email_count = fields.Integer(string="Unique Emails", readonly=True)
    recipient_ids = fields.One2many(
        "sale.customer.bulk.mail.recipient",
        "bulk_mail_id",
        string="Recipients",
        readonly=True,
    )


class SaleCustomerBulkMailRecipient(models.Model):
    _name = "sale.customer.bulk.mail.recipient"
    _description = "Sale Customer Bulk Mail Recipient"
    _order = "id"

    bulk_mail_id = fields.Many2one(
        "sale.customer.bulk.mail",
        string="Bulk Mail",
        required=True,
        ondelete="cascade",
        readonly=True,
    )
    partner_id = fields.Many2one(
        "res.partner",
        string="Customer",
        readonly=True,
    )
    email = fields.Char(string="Email", required=True, readonly=True)
    mail_mail_id = fields.Many2one(
        "mail.mail",
        string="Mail",
        readonly=True,
    )
    mail_state = fields.Char(string="Mail Status", readonly=True)
