from odoo import http, fields, _
from odoo.http import request


class SaleApprovalController(http.Controller):

    @http.route(
        '/sale/approve/<string:token>',
        type='http',
        auth='public',
        website=False,
        csrf=False,
    )
    def approve_quotation(self, token, **kwargs):
        SaleOrder = request.env['sale.order'].sudo()
        order = SaleOrder.search([('approval_token', '=', token)], limit=1)

        if not order:
            return request.make_response(
                self._html_page(
                    title='Invalid Link',
                    color='#dc3545',
                    icon='&#10008;',
                    heading='Invalid or Expired Link',
                    message='This approval link is invalid or has already been used.',
                )
            )

        if order.approval_done:
            return request.make_response(
                self._html_page(
                    title='Already Approved',
                    color='#17a2b8',
                    icon='&#8505;',
                    heading='Already Approved',
                    message='Quotation <strong>%s</strong> has already been approved.' % order.name,
                    order=order,
                )
            )

        order.write({
            'approval_done': True,
            'approved_by': request.env.ref('base.user_admin').id,
            'approved_date': fields.Datetime.now(),
            'approval_token': False,
        })
        order.message_post(
            body='Quotation approved via email link.',
            subtype_xmlid='mail.mt_note',
        )

        template = request.env.ref(
            'sale_approval_custom.email_template_sale_approval_done',
            raise_if_not_found=False,
        )
        if template and order.user_id and order.user_id.email:
            template.sudo().send_mail(order.id, force_send=True)

        return request.make_response(
            self._html_page(
                title='Approved!',
                color='#28a745',
                icon='&#10004;',
                heading='Quotation Approved!',
                message='Quotation <strong>%s</strong> for <strong>%s</strong> has been approved successfully.' % (
                    order.name, order.partner_id.name
                ),
                order=order,
            )
        )

    def _html_page(self, title, color, icon, heading, message, order=None):
        view_button = ''
        if order:
            base_url = request.env['ir.config_parameter'].sudo().get_param('web.base.url')
            view_button = '''
            <a href="%s/odoo/sales/%s"
               style="display:inline-block;margin-top:20px;padding:11px 28px;
                      background:%s;color:#fff;border-radius:5px;
                      text-decoration:none;font-weight:bold;font-size:14px;">
                &#128196; View Quotation
            </a>
            ''' % (base_url, order.id, color)

        html = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8"/>
    <meta name="viewport" content="width=device-width,initial-scale=1"/>
    <title>%s</title>
    <style>
        * { box-sizing:border-box; margin:0; padding:0; }
        body { font-family:Arial,sans-serif; display:flex; justify-content:center;
               align-items:center; min-height:100vh; background:#f0f2f5; }
        .card { background:#fff; border-radius:10px; padding:48px 40px; text-align:center;
                max-width:480px; width:90%%; box-shadow:0 4px 20px rgba(0,0,0,.1); }
        .icon { font-size:64px; color:%s; margin-bottom:16px; }
        h2 { color:%s; font-size:24px; margin-bottom:12px; }
        p { color:#555; font-size:15px; line-height:1.5; }
    </style>
</head>
<body>
    <div class="card">
        <div class="icon">%s</div>
        <h2>%s</h2>
        <p>%s</p>
        %s
    </div>
</body>
</html>''' % (title, color, color, icon, heading, message, view_button)
        return html.encode('utf-8')
