from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.mail import email_normalize


class SaleCustomerBulkMailWizard(models.TransientModel):
    _name = "sale.customer.bulk.mail.wizard"
    _description = "Sale Customer Bulk Mail Wizard"
    

    subject = fields.Char(string="Subject", required=True)
    body_html = fields.Html(string="Message", required=True)
    customer_count = fields.Integer(
        string="Customers",
        compute="_compute_recipient_counts",
        readonly=True,
    )
    email_count = fields.Integer(
        string="Unique Emails",
        compute="_compute_recipient_counts",
        readonly=True,
    )

    def _get_customer_partners(self):
        return self.env["res.partner"].search([
            ("active", "=", True),
            ("customer_rank", ">", 0),
            ("supplier_rank", "=", 0),
            ("type", "!=", "private"),
            ("email", "!=", False),
        ])

    def _get_recipient_map(self):
        recipients = {}
        for partner in self._get_customer_partners():
            normalized_email = email_normalize(partner.email, strict=False)
            if normalized_email and normalized_email not in recipients:
                recipients[normalized_email] = partner
        return recipients

    @api.depends("subject", "body_html")
    def _compute_recipient_counts(self):
        recipient_map = self._get_recipient_map()
        partners = self._get_customer_partners()
        for wizard in self:
            wizard.customer_count = len(partners)
            wizard.email_count = len(recipient_map)

    def action_send_mail_to_customers(self):
        self.ensure_one()
        recipient_map = self._get_recipient_map()
        if not recipient_map:
            raise UserError(_("No customer with a valid email address was found."))

        sender = (
            self.env.user.email_formatted
            or self.env.user.partner_id.email_formatted
            or self.env.company.partner_id.email_formatted
        )
        if not sender:
            raise UserError(_("Please configure an email address for the current user or company before sending emails."))

        history = self.env["sale.customer.bulk.mail"].create({
            "subject": self.subject,
            "body_html": self.body_html,
            "sent_on": fields.Datetime.now(),
            "user_id": self.env.user.id,
            "company_id": self.env.company.id,
            "sender": sender,
            "customer_count": len(self._get_customer_partners()),
            "email_count": len(recipient_map),
        })

        mail_values_list = []
        recipient_entries = []
        author_id = self.env.user.partner_id.id
        for email_to, partner in recipient_map.items():
            recipient_entries.append((email_to, partner))
            mail_values_list.append({
                "subject": self.subject,
                "body_html": self.body_html,
                "email_to": email_to,
                "email_from": sender,
                "reply_to": sender,
                "author_id": author_id,
                "recipient_ids": [(6, 0, [partner.id])],
                "auto_delete": False,
            })

        mails = self.env["mail.mail"].sudo().create(mail_values_list)
        mails.send()
        history.write({
            "recipient_ids": [
                (0, 0, {
                    "partner_id": partner.id,
                    "email": email_to,
                    "mail_mail_id": mail.id,
                    "mail_state": mail.state,
                })
                for mail, (email_to, partner) in zip(mails, recipient_entries)
            ],
        })

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Customer emails sent"),
                "message": _(
                    "Sent %(count)s email(s) to customer recipients and saved the message history.",
                    count=len(mail_values_list),
                ),
                "type": "success",
                "sticky": False,
            },
        }
