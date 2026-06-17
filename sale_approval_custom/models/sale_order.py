from odoo import models, fields, _
from odoo.exceptions import UserError
import uuid


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    approval_requested = fields.Boolean(string='Approval Requested', default=False, copy=False)
    approval_done = fields.Boolean(string='Approval Done', default=False, copy=False)
    approval_request_date = fields.Datetime(string='Approval Request Date', copy=False)
    approved_by = fields.Many2one('res.users', string='Approved By', copy=False)
    approved_date = fields.Datetime(string='Approved Date', copy=False)
    approval_token = fields.Char(string='Approval Token', copy=False, readonly=True)

    def _get_approver_users(self):
        # Search by name — avoids any XML ID / module name mismatch
        group = self.env['res.groups'].search([('name', '=', 'Is Sale Approver')], limit=1)
        if not group:
            return self.env['res.users']
        self.env.cr.execute(
            """
            SELECT gu.uid
            FROM res_groups_users_rel gu
            JOIN res_users u ON u.id = gu.uid
            WHERE gu.gid = %s AND u.active = TRUE
            """,
            (group.id,),
        )
        user_ids = [row[0] for row in self.env.cr.fetchall()]
        return self.env['res.users'].browse(user_ids)

    def _get_approval_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return '%s/sale/approve/%s' % (base_url, self.approval_token)

    def _get_order_url(self):
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        return '%s/odoo/sales/%s' % (base_url, self.id)

    def action_send_for_approval(self):
        self.ensure_one()
        approvers = self._get_approver_users()
        if not approvers:
            raise UserError(_(
                'No Sale Approver is configured. '
                'Please assign the "Is Sale Approver" group to at least one user '
                'via Settings > Users.'
            ))

        token = uuid.uuid4().hex
        self.write({
            'approval_requested': True,
            'approval_request_date': fields.Datetime.now(),
            'approval_token': token,
        })

        template = self.env.ref(
            'sale_approval_custom.email_template_sale_approval_request',
            raise_if_not_found=False,
        )
        if template:
            for approver in approvers:
                template.send_mail(
                    self.id,
                    force_send=True,
                    email_values={'email_to': approver.email},
                )

        self.message_post(
            body=_('Approval request sent to: %s') % ', '.join(approvers.mapped('name')),
            subtype_xmlid='mail.mt_note',
        )
        return True

    def action_approve_quotation(self):
        self.ensure_one()
        if not self.env.user.has_group('sale_approval_custom.group_sale_approver'):
            raise UserError(_('Only a Sale Approver can approve quotations.'))
        self.write({
            'approval_done': True,
            'approved_by': self.env.uid,
            'approved_date': fields.Datetime.now(),
            'approval_token': False,
        })
        self.message_post(
            body=_('Quotation approved by %s.') % self.env.user.name,
            subtype_xmlid='mail.mt_note',
        )
        template = self.env.ref(
            'sale_approval_custom.email_template_sale_approval_done',
            raise_if_not_found=False,
        )
        if template and self.user_id and self.user_id.email:
            template.send_mail(self.id, force_send=True)
        return True

    def action_reject_approval(self):
        self.ensure_one()
        if not self.env.user.has_group('sale_approval_custom.group_sale_approver'):
            raise UserError(_('Only a Sale Approver can reject quotations.'))
        self.write({
            'approval_requested': False,
            'approval_done': False,
            'approved_by': False,
            'approved_date': False,
            'approval_token': False,
        })
        self.message_post(
            body=_('Approval rejected by %s. Quotation returned for revision.') % self.env.user.name,
            subtype_xmlid='mail.mt_note',
        )
        return True
