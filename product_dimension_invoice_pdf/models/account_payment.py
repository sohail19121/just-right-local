from odoo import _, fields, models


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    def _get_payment_receipt_report_values(self):
        self.ensure_one()
        values = super()._get_payment_receipt_report_values()

        documents = self.reconciled_invoice_ids or self.reconciled_bill_ids
        if not documents:
            documents = self.invoice_ids.filtered(
                lambda move: move.move_type in (
                    'out_invoice',
                    'out_refund',
                    'out_receipt',
                    'in_invoice',
                    'in_refund',
                    'in_receipt',
                )
            )

        documents = documents.sorted(
            lambda move: (
                move.invoice_date or move.date or fields.Date.context_today(self),
                move.name or '',
            )
        )

        invoice_amount_by_document_id = {}
        payment_amount_by_document_id = {}
        for document in documents:
            invoice_amount_by_document_id[document.id] = abs(document.amount_total)

            paid_amount = 0.0
            partials, _exchange_moves = document._get_reconciled_invoices_partials()
            for partial, _partial_amount, counterpart_line in partials:
                if counterpart_line.payment_id != self:
                    continue
                amount_currency = (
                    partial.debit_amount_currency
                    if counterpart_line == partial.debit_move_id
                    else partial.credit_amount_currency
                )
                paid_amount += abs(amount_currency)

            payment_amount_by_document_id[document.id] = paid_amount

        values.update({
            'receipt_documents': documents,
            'invoice_amount_by_document_id': invoice_amount_by_document_id,
            'payment_amount_by_document_id': payment_amount_by_document_id,
            'payment_reference_display': self.payment_reference or self.memo or '',
            'payment_mode_display': self.payment_method_line_id.name or self.journal_id.display_name or '',
            'receipt_partner_label': _('Received From') if self.payment_type == 'inbound' else _('Paid To'),
            'receipt_amount_label': _('Amount Received') if self.payment_type == 'inbound' else _('Amount Paid'),
            'receipt_document_label': _('Invoice Number') if self.payment_type == 'inbound' else _('Bill Number'),
            'receipt_document_date_label': _('Invoice Date') if self.payment_type == 'inbound' else _('Bill Date'),
            'receipt_document_amount_label': _('Invoice Amount') if self.payment_type == 'inbound' else _('Bill Amount'),
            'receipt_has_documents': bool(documents),
        })
        return values

    def action_download_payment_receipt(self):
        return self.env.ref('product_dimension_invoice_pdf.action_report_payment_receipt_download').report_action(self)

    def _get_payment_receipt_report_base_filename(self):
        self.ensure_one()
        return self.name or self.payment_reference or _('Payment Receipt')

    def _format_payment_receipt_amount(self, amount, currency=None):
        self.ensure_one()
        currency = currency or self.currency_id
        if not currency:
            return f"{amount:,.2f}"
        return currency.format(amount).replace('\xa0', ' ').replace('\ufeff', '')

    def _sanitize_payment_receipt_text(self, value):
        self.ensure_one()
        if not value:
            return ''

        text = str(value)
        try:
            # Repair classic UTF-8-vs-cp1252 mojibake such as "â€“".
            text = text.encode('cp1252').decode('utf-8')
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass

        return (
            text.replace('\xa0', ' ')
                .replace('\ufeff', '')
                .replace('–', '-')
                .replace('—', '-')
                .replace('‑', '-')
        )
