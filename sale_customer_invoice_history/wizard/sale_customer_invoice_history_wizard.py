from dateutil.relativedelta import relativedelta

from odoo import _, api, fields, models


class SaleCustomerInvoiceHistoryWizard(models.TransientModel):
    _name = "sale.customer.invoice.history.wizard"
    _description = "Sale Customer Invoice History Wizard"

    sale_order_id = fields.Many2one("sale.order", string="Sale Order", required=True, readonly=True)
    partner_id = fields.Many2one(related="sale_order_id.partner_id", string="Customer", readonly=True)
    company_id = fields.Many2one(related="sale_order_id.company_id", string="Company", readonly=True)
    company_currency_id = fields.Many2one(
        related="sale_order_id.company_id.currency_id",
        string="Company Currency",
        readonly=True,
    )
    sale_order_state = fields.Selection(related="sale_order_id.state", string="Quotation Status", readonly=True)
    sale_order_currency_id = fields.Many2one(
        related="sale_order_id.currency_id",
        string="Quotation Currency",
        readonly=True,
    )
    sale_order_amount_total = fields.Monetary(
        related="sale_order_id.amount_total",
        string="Quotation Total",
        currency_field="sale_order_currency_id",
        readonly=True,
    )
    current_order_invoice_count = fields.Integer(
        related="sale_order_id.invoice_count",
        string="Current Order Invoices",
        readonly=True,
    )
    search_term = fields.Char(
        string="Search",
        help="Search by invoice number, reference, payment reference, or source document.",
    )
    product_id = fields.Many2one("product.product", string="Product")
    date_from = fields.Date(string="From Date")
    date_to = fields.Date(string="To Date")
    move_state_filter = fields.Selection(
        [
            ("posted", "Posted"),
            ("draft", "Draft"),
            ("cancel", "Cancelled"),
            ("all", "All"),
        ],
        string="Invoice State",
        default="posted",
    )
    doc_type_filter = fields.Selection(
        [
            ("all", "Invoices & Credit Notes"),
            ("invoice", "Invoices Only"),
            ("credit_note", "Credit Notes Only"),
        ],
        string="Document Type",
        default="all",
    )
    payment_filter = fields.Selection(
        [
            ("all", "All"),
            ("open", "Open"),
            ("paid", "Paid"),
            ("partial", "Partial"),
            ("in_payment", "In Payment"),
            ("overdue", "Overdue"),
        ],
        string="Payment Status",
        default="all",
    )
    exclude_current_order_invoices = fields.Boolean(
        string="Hide Current Order Invoices",
        default=True,
        help="Exclude invoices already linked to this sale order.",
    )
    customer_posted_invoice_count = fields.Integer(
        string="Customer Posted Docs",
        compute="_compute_customer_snapshot",
        readonly=True,
    )
    customer_total_invoiced = fields.Monetary(
        string="Customer Net Invoiced",
        currency_field="company_currency_id",
        compute="_compute_customer_snapshot",
        readonly=True,
    )
    customer_open_invoice_count = fields.Integer(
        string="Customer Open Docs",
        compute="_compute_customer_snapshot",
        readonly=True,
    )
    customer_open_amount = fields.Monetary(
        string="Customer Open Amount",
        currency_field="company_currency_id",
        compute="_compute_customer_snapshot",
        readonly=True,
    )
    customer_last_invoice_name = fields.Char(
        string="Latest Invoice",
        compute="_compute_customer_snapshot",
        readonly=True,
    )
    customer_last_invoice_date = fields.Date(
        string="Latest Invoice Date",
        compute="_compute_customer_snapshot",
        readonly=True,
    )
    invoice_ids = fields.Many2many(
        "account.move",
        string="Previous Invoices",
        compute="_compute_invoice_snapshot",
        readonly=True,
    )
    invoice_count = fields.Integer(
        string="Invoice Count",
        compute="_compute_invoice_snapshot",
        readonly=True,
    )
    total_invoiced = fields.Monetary(
        string="Net Invoiced",
        currency_field="company_currency_id",
        compute="_compute_invoice_snapshot",
        readonly=True,
    )
    outstanding_amount = fields.Monetary(
        string="Outstanding",
        currency_field="company_currency_id",
        compute="_compute_invoice_snapshot",
        readonly=True,
    )
    open_invoice_count = fields.Integer(
        string="Open Docs",
        compute="_compute_invoice_snapshot",
        readonly=True,
    )
    paid_invoice_count = fields.Integer(
        string="Paid Docs",
        compute="_compute_invoice_snapshot",
        readonly=True,
    )
    overdue_count = fields.Integer(
        string="Overdue Count",
        compute="_compute_invoice_snapshot",
        readonly=True,
    )
    overdue_amount = fields.Monetary(
        string="Overdue Amount",
        currency_field="company_currency_id",
        compute="_compute_invoice_snapshot",
        readonly=True,
    )
    last_invoice_date = fields.Date(
        string="Last Invoice Date",
        compute="_compute_invoice_snapshot",
        readonly=True,
    )

    @api.depends("sale_order_id", "sale_order_id.partner_id")
    def _compute_customer_snapshot(self):
        account_move = self.env["account.move"]
        open_payment_states = ("not_paid", "partial", "in_payment")

        for wizard in self:
            if not wizard.sale_order_id or not wizard.partner_id:
                wizard.customer_posted_invoice_count = 0
                wizard.customer_total_invoiced = 0.0
                wizard.customer_open_invoice_count = 0
                wizard.customer_open_amount = 0.0
                wizard.customer_last_invoice_name = False
                wizard.customer_last_invoice_date = False
                continue

            customer_docs = account_move.search(
                [
                    ("commercial_partner_id", "=", wizard.partner_id.commercial_partner_id.id),
                    ("move_type", "in", ("out_invoice", "out_refund")),
                    ("state", "=", "posted"),
                ],
                order="invoice_date desc, id desc",
            )
            open_docs = customer_docs.filtered(
                lambda move: move.payment_state in open_payment_states
            )
            latest_doc = customer_docs[:1]

            wizard.customer_posted_invoice_count = len(customer_docs)
            wizard.customer_total_invoiced = sum(customer_docs.mapped("amount_total_signed"))
            wizard.customer_open_invoice_count = len(open_docs)
            wizard.customer_open_amount = sum(open_docs.mapped("amount_residual_signed"))
            wizard.customer_last_invoice_name = latest_doc.name or latest_doc.ref or False
            wizard.customer_last_invoice_date = latest_doc.invoice_date if latest_doc else False

    @api.depends(
        "sale_order_id",
        "sale_order_id.partner_id",
        "sale_order_id.invoice_ids",
        "search_term",
        "product_id",
        "date_from",
        "date_to",
        "move_state_filter",
        "doc_type_filter",
        "payment_filter",
        "exclude_current_order_invoices",
    )
    def _compute_invoice_snapshot(self):
        account_move = self.env["account.move"]
        today = fields.Date.context_today(self)
        open_payment_states = ("not_paid", "partial", "in_payment")

        for wizard in self:
            if not wizard.sale_order_id or not wizard.partner_id:
                wizard.invoice_ids = account_move.browse()
                wizard.invoice_count = 0
                wizard.total_invoiced = 0.0
                wizard.outstanding_amount = 0.0
                wizard.open_invoice_count = 0
                wizard.paid_invoice_count = 0
                wizard.overdue_count = 0
                wizard.overdue_amount = 0.0
                wizard.last_invoice_date = False
                continue

            invoices = account_move.search(
                wizard._get_invoice_domain(),
                order="invoice_date desc, id desc",
            )
            open_invoices = invoices.filtered(lambda move: move.payment_state in open_payment_states)
            overdue_invoices = open_invoices.filtered(
                lambda move: move.invoice_date_due and move.invoice_date_due < today
            )

            wizard.invoice_ids = invoices
            wizard.invoice_count = len(invoices)
            wizard.total_invoiced = sum(invoices.mapped("amount_total_signed"))
            wizard.outstanding_amount = sum(open_invoices.mapped("amount_residual_signed"))
            wizard.open_invoice_count = len(open_invoices)
            wizard.paid_invoice_count = len(
                invoices.filtered(lambda move: move.payment_state == "paid")
            )
            wizard.overdue_count = len(overdue_invoices)
            wizard.overdue_amount = sum(overdue_invoices.mapped("amount_residual_signed"))
            wizard.last_invoice_date = invoices[:1].invoice_date if invoices else False

    @api.onchange(
        "search_term",
        "product_id",
        "date_from",
        "date_to",
        "move_state_filter",
        "doc_type_filter",
        "payment_filter",
        "exclude_current_order_invoices",
    )
    def _onchange_filters(self):
        self._compute_invoice_snapshot()

    @api.onchange("date_from", "date_to")
    def _onchange_date_range(self):
        if self.date_from and self.date_to and self.date_from > self.date_to:
            self.date_to = False
            return {
                "warning": {
                    "title": _("Invalid Date Range"),
                    "message": _("The end date must be greater than or equal to the start date."),
                }
            }
        return {}

    def _get_invoice_domain(self):
        self.ensure_one()

        partner = self.partner_id.commercial_partner_id
        domain = [
            ("commercial_partner_id", "=", partner.id),
        ]

        if self.doc_type_filter == "invoice":
            domain.append(("move_type", "=", "out_invoice"))
        elif self.doc_type_filter == "credit_note":
            domain.append(("move_type", "=", "out_refund"))
        else:
            domain.append(("move_type", "in", ("out_invoice", "out_refund")))

        if self.move_state_filter != "all":
            domain.append(("state", "=", self.move_state_filter))

        if self.date_from:
            domain.append(("invoice_date", ">=", self.date_from))
        if self.date_to:
            domain.append(("invoice_date", "<=", self.date_to))
        if self.product_id:
            domain.append(("invoice_line_ids.product_id", "=", self.product_id.id))

        if self.exclude_current_order_invoices and self.sale_order_id.invoice_ids:
            domain.append(("id", "not in", self.sale_order_id.invoice_ids.ids))

        if self.payment_filter == "open":
            domain.append(("payment_state", "in", ("not_paid", "partial", "in_payment")))
        elif self.payment_filter == "paid":
            domain.append(("payment_state", "=", "paid"))
        elif self.payment_filter == "partial":
            domain.append(("payment_state", "=", "partial"))
        elif self.payment_filter == "in_payment":
            domain.append(("payment_state", "=", "in_payment"))
        elif self.payment_filter == "overdue":
            domain.extend(
                [
                    ("state", "=", "posted"),
                    ("payment_state", "in", ("not_paid", "partial", "in_payment")),
                    ("invoice_date_due", "<", fields.Date.context_today(self)),
                ]
            )

        if self.search_term:
            domain.extend(
                [
                    "|",
                    "|",
                    "|",
                    ("name", "ilike", self.search_term),
                    ("ref", "ilike", self.search_term),
                    ("payment_reference", "ilike", self.search_term),
                    ("invoice_origin", "ilike", self.search_term),
                ]
            )

        return domain

    def _reopen_wizard(self):
        self.ensure_one()
        view = self.env.ref(
            "sale_customer_invoice_history.view_sale_customer_invoice_history_wizard_form"
        )
        return {
            "type": "ir.actions.act_window",
            "name": _("Customer Invoice History"),
            "res_model": "sale.customer.invoice.history.wizard",
            "view_mode": "form",
            "views": [(view.id, "form")],
            "res_id": self.id,
            "target": "new",
        }

    def _apply_filter_values(self, values):
        self.ensure_one()
        self.write(values)
        return self._reopen_wizard()

    def action_show_recent_90_days(self):
        self.ensure_one()
        today = fields.Date.context_today(self)
        return self._apply_filter_values(
            {
                "date_from": today - relativedelta(days=90),
                "date_to": today,
                "move_state_filter": "posted",
            }
        )

    def action_show_open_items(self):
        self.ensure_one()
        return self._apply_filter_values(
            {
                "move_state_filter": "posted",
                "payment_filter": "open",
            }
        )

    def action_show_overdue_items(self):
        self.ensure_one()
        return self._apply_filter_values(
            {
                "move_state_filter": "posted",
                "payment_filter": "overdue",
            }
        )

    def action_reset_filters(self):
        return self._apply_filter_values(
            {
                "search_term": False,
                "product_id": False,
                "date_from": False,
                "date_to": False,
                "move_state_filter": "posted",
                "doc_type_filter": "all",
                "payment_filter": "all",
                "exclude_current_order_invoices": True,
            }
        )

    def action_open_filtered_invoices(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("account.action_move_out_invoice_type")
        action["name"] = _("Invoice History - %s") % self.partner_id.display_name
        action["domain"] = [("id", "in", self.invoice_ids.ids)] if self.invoice_ids else [("id", "=", 0)]
        action["context"] = {
            "default_move_type": "out_invoice",
        }
        return action
