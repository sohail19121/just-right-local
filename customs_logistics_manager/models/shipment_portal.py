from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .logistics_constants import SHIPMENT_TYPES


class ShipmentPortalRecord(models.Model):
    _name = "shipment.portal.record"
    _description = "Shipment Portal Record"
    _inherit = ["mail.thread", "mail.activity.mixin", "logistics.documents.mixin"]
    _order = "etd desc, id desc"
    _check_company_auto = True

    name = fields.Char(
        string="Shipment Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
        index=True,
        tracking=True,
    )
    partner_id = fields.Many2one("res.partner", string="Customer", required=True, tracking=True, index=True)
    responsible_id = fields.Many2one("res.partner", string="Responsible", tracking=True)
    shipment_type = fields.Selection(
        selection=SHIPMENT_TYPES,
        string="Shipment Type",
        required=True,
        tracking=True,
        index=True,
    )
    container_number = fields.Char(string="Container Number", tracking=True)
    vessel_name = fields.Char(string="Vessel Name", tracking=True)
    flight_number = fields.Char(string="Flight Number", tracking=True)
    vehicle_number = fields.Char(string="Vehicle Number", tracking=True)
    driver_name = fields.Char(string="Driver Name", tracking=True)
    etd = fields.Date(string="ETD", tracking=True, index=True)
    eta = fields.Date(string="ETA", tracking=True, index=True)
    incoterm_id = fields.Many2one("account.incoterms", string="Incoterm", tracking=True)
    incoterm_location = fields.Char(string="Incoterm Location", tracking=True)
    port_of_loading = fields.Char(string="Loading Place", tracking=True)
    port_of_loading_country_id = fields.Many2one("res.country", string="Loading Place Country", tracking=True)
    port_of_discharge = fields.Char(string="Discharge Place", tracking=True)
    port_of_discharge_country_id = fields.Many2one("res.country", string="Discharge Place Country", tracking=True)
    invoice_ids = fields.Many2many(
        "account.move",
        "shipment_portal_account_move_rel",
        "shipment_id",
        "invoice_id",
        string="Invoices / Bills",
        domain="[('move_type', 'in', ('out_invoice', 'out_refund', 'in_invoice', 'in_refund'))]",
    )
    sale_order_id = fields.Many2one("sale.order", string="Sale Order", tracking=True)
    purchase_order_id = fields.Many2one("purchase.order", string="Purchase Order", tracking=True)
    picking_id = fields.Many2one("stock.picking", string="Transfer", tracking=True, check_company=True)
    map_partner_id = fields.Many2one(
        "res.partner",
        string="Map Location Partner",
        compute="_compute_map_partner_id",
        store=True,
        compute_sudo=True,
    )
    product_line_ids = fields.One2many(
        "shipment.portal.product.line",
        "shipment_id",
        string="Products",
    )
    charge_line_ids = fields.One2many(
        "shipment.portal.charge.line",
        "shipment_id",
        string="Charges",
    )
    charge_untaxed_amount = fields.Monetary(
        string="Untaxed Amount",
        compute="_compute_charge_total",
        currency_field="currency_id",
    )
    charge_tax_amount = fields.Monetary(
        string="Taxes",
        compute="_compute_charge_total",
        currency_field="currency_id",
    )
    charge_total = fields.Monetary(
        string="Total Charges",
        compute="_compute_charge_total",
        currency_field="currency_id",
    )
    product_line_count = fields.Integer(
        string="Product Count",
        compute="_compute_linked_record_counts",
    )
    customs_audit_log_ids = fields.One2many(
        "customs.audit.log",
        "shipment_id",
        string="Customs Audit Logs",
    )
    customs_audit_log_count = fields.Integer(
        string="Audit Log Count",
        compute="_compute_linked_record_counts",
    )
    boe_log_ids = fields.One2many(
        "boe.log",
        "shipment_id",
        string="BOE Logs",
    )
    boe_log_tag_ids = fields.Many2many(
        "boe.log",
        string="BOEs",
        compute="_compute_boe_log_tag_ids",
    )
    boe_log_count = fields.Integer(
        string="BOE Count",
        compute="_compute_linked_record_counts",
    )
    gatepass_ids = fields.One2many(
        "local.gatepass.log",
        "shipment_id",
        string="Gatepasses",
    )
    gatepass_count = fields.Integer(
        string="Gatepass Count",
        compute="_compute_linked_record_counts",
    )
    portal_order_type = fields.Selection(
        [
            ("sale", "Sale Order"),
            ("purchase", "Purchase Order"),
        ],
        string="Portal Order Type",
        compute="_compute_portal_order_link",
        compute_sudo=True,
    )
    portal_order_label = fields.Char(
        string="Portal Order Label",
        compute="_compute_portal_order_link",
        compute_sudo=True,
    )
    portal_order_reference = fields.Char(
        string="Portal Order Reference",
        compute="_compute_portal_order_link",
        compute_sudo=True,
    )
    portal_order_url = fields.Char(
        string="Portal Order URL",
        compute="_compute_portal_order_link",
        compute_sudo=True,
    )
    portal_invoice_count = fields.Integer(
        string="Portal Invoice Count",
        compute="_compute_portal_invoice_count",
        compute_sudo=True,
    )
    portal_payment_term_name = fields.Char(
        string="Portal Payment Term",
        compute="_compute_portal_reference_labels",
        compute_sudo=True,
    )
    portal_incoterm_name = fields.Char(
        string="Portal Incoterm",
        compute="_compute_portal_reference_labels",
        compute_sudo=True,
    )
    payment_term_id = fields.Many2one("account.payment.term", string="Payment Term", tracking=True)
    payment_due_date = fields.Date(
        string="Payment Due Date",
        compute="_compute_payment_due_date",
        store=True,
    )
    total_invoice_amount = fields.Monetary(
        string="Total Invoice Amount",
        compute="_compute_total_invoice_amount",
        store=True,
        currency_field="currency_id",
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("sent_to_customer", "Sent to Customer"),
            ("completed", "Completed"),
        ],
        string="Status",
        default="draft",
        tracking=True,
        copy=False,
        index=True,
    )
    internal_notes = fields.Text(string="Internal Notes")
    updated_by_sales = fields.Many2one("res.users", string="Updated by Sales", tracking=True)
    updated_by_logistics = fields.Many2one("res.users", string="Updated by Logistics", tracking=True)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
        index=True,
    )
    payment_status = fields.Selection(
        [
            ("no_invoice", "No Invoice"),
            ("not_paid", "Not Paid"),
            ("partial", "Partially Paid"),
            ("paid", "Paid"),
        ],
        string="Payment Status",
        compute="_compute_payment_status",
        store=True,
    )

    @api.depends("invoice_ids.amount_total_signed")
    def _compute_total_invoice_amount(self):
        for record in self:
            record.total_invoice_amount = sum(abs(move.amount_total_signed) for move in record.invoice_ids)

    @api.depends(
        "charge_line_ids.amount_subtotal",
        "charge_line_ids.amount_tax",
        "charge_line_ids.amount_total",
    )
    def _compute_charge_total(self):
        for record in self:
            record.charge_untaxed_amount = sum(record.charge_line_ids.mapped("amount_subtotal"))
            record.charge_tax_amount = sum(record.charge_line_ids.mapped("amount_tax"))
            record.charge_total = sum(record.charge_line_ids.mapped("amount_total"))

    @api.depends("payment_term_id", "etd", "eta")
    def _compute_payment_due_date(self):
        for record in self:
            base_date = record.eta or record.etd or fields.Date.context_today(self)
            if record.payment_term_id and base_date:
                due_dates = [line._get_due_date(base_date) for line in record.payment_term_id.line_ids]
                record.payment_due_date = max(due_dates) if due_dates else base_date
            else:
                record.payment_due_date = base_date

    @api.depends("boe_log_ids")
    def _compute_boe_log_tag_ids(self):
        for record in self:
            record.boe_log_tag_ids = record.boe_log_ids

    @api.depends(
        "partner_id",
        "port_of_loading",
        "port_of_loading_country_id",
        "port_of_discharge",
        "port_of_discharge_country_id",
    )
    def _compute_map_partner_id(self):
        for record in self:
            port_name = record.port_of_loading or record.port_of_discharge or False
            country = record.port_of_loading_country_id or record.port_of_discharge_country_id
            if country or port_name:
                record.map_partner_id = record._get_or_create_map_partner(port_name, country)
            else:
                record.map_partner_id = record.partner_id

    @api.depends("product_line_ids", "customs_audit_log_ids", "boe_log_ids", "gatepass_ids")
    def _compute_linked_record_counts(self):
        ProductLine = self.env["shipment.portal.product.line"].sudo()
        AuditLog = self.env["customs.audit.log"].sudo()
        BoeLog = self.env["boe.log"].sudo()
        Gatepass = self.env["local.gatepass.log"].sudo()
        for record in self:
            record.product_line_count = ProductLine.search_count([("shipment_id", "=", record.id)])
            record.customs_audit_log_count = AuditLog.search_count([("shipment_id", "=", record.id)])
            record.boe_log_count = BoeLog.search_count([("shipment_id", "=", record.id)])
            record.gatepass_count = Gatepass.search_count([("shipment_id", "=", record.id)])

    @api.depends("invoice_ids")
    def _compute_portal_invoice_count(self):
        for record in self:
            record.portal_invoice_count = len(record.invoice_ids)

    @api.depends("payment_term_id.name", "incoterm_id.code", "incoterm_id.name")
    def _compute_portal_reference_labels(self):
        for record in self:
            record.portal_payment_term_name = record.payment_term_id.name or False
            record.portal_incoterm_name = (
                record.incoterm_id.code
                or record.incoterm_id.name
                or False
            )

    @api.depends(
        "sale_order_id",
        "sale_order_id.name",
        "sale_order_id.access_url",
        "sale_order_id.access_token",
        "purchase_order_id",
        "purchase_order_id.name",
        "purchase_order_id.access_url",
        "purchase_order_id.access_token",
    )
    def _compute_portal_order_link(self):
        for record in self:
            record.portal_order_type = False
            record.portal_order_label = False
            record.portal_order_reference = False
            record.portal_order_url = False

            order = record.sale_order_id or record.purchase_order_id
            if not order:
                continue

            if record.sale_order_id:
                record.portal_order_type = "sale"
                record.portal_order_label = _("Sale Order")
                fallback_url = "/my/orders/%s" % record.sale_order_id.id
            else:
                record.portal_order_type = "purchase"
                record.portal_order_label = _("Purchase Order")
                fallback_url = "/my/purchase/%s" % record.purchase_order_id.id

            portal_url = order.access_url or fallback_url
            access_token = order.access_token
            if access_token and "access_token=" not in portal_url:
                separator = "&" if "?" in portal_url else "?"
                portal_url = "%s%saccess_token=%s" % (portal_url, separator, access_token)

            record.portal_order_reference = order.name
            record.portal_order_url = portal_url

    def _get_source_order(self):
        self.ensure_one()
        return self.sale_order_id or self.purchase_order_id

    @api.model
    def _get_or_create_map_partner(self, port_name=False, country=False):
        Partner = self.env["res.partner"].sudo().with_context(active_test=False)
        ref = "CLM-MAP-%s-%s" % (
            country.id if country else 0,
            (port_name or "location").strip(),
        )
        partner = Partner.search([("ref", "=", ref)], limit=1)
        if partner:
            return partner
        display_name = ", ".join(part for part in [port_name, country.name if country else False] if part) or _("Shipment Map Location")
        return Partner.create(
            {
                "name": display_name,
                "city": port_name or False,
                "country_id": country.id if country else False,
                "ref": ref,
                "type": "other",
            }
        )

    def _get_source_order_lines(self):
        self.ensure_one()
        source_order = self._get_source_order()
        if not source_order:
            return self.env["sale.order.line"]
        source_lines = source_order.order_line.filtered(lambda line: not line.display_type and line.product_id)
        if self.sale_order_id:
            if self.picking_id and self.picking_id.sale_id == self.sale_order_id:
                quantity_by_line = self.picking_id._get_sale_logistics_qty_by_line_id()
            else:
                quantity_by_line = source_order._get_sale_logistics_qty_by_line_id()
            return source_lines.filtered(lambda line: quantity_by_line.get(line.id))
        if self.picking_id and self.picking_id.purchase_id == self.purchase_order_id:
            quantity_by_line = self.picking_id._get_purchase_logistics_qty_by_line_id()
        else:
            quantity_by_line = source_order._get_purchase_logistics_qty_by_line_id()
        return source_lines.filtered(lambda line: quantity_by_line.get(line.id))

    def _get_source_pickings(self):
        self.ensure_one()
        if self.picking_id:
            return self.picking_id.exists()
        source_order = self._get_source_order()
        if not source_order:
            return self.env["stock.picking"]
        picking_type_code = "outgoing" if self.sale_order_id else "incoming"
        return source_order.picking_ids.filtered(
            lambda picking: picking.state != "cancel" and picking.picking_type_code == picking_type_code
        )

    def _prepare_product_line_vals_from_source_line(self, source_line):
        self.ensure_one()
        is_sale = bool(self.sale_order_id)
        if is_sale:
            if self.picking_id and self.picking_id.sale_id == self.sale_order_id:
                quantity = self.picking_id._get_sale_logistics_qty_by_line_id().get(source_line.id, source_line.product_uom_qty)
            else:
                quantity = self.sale_order_id._get_sale_logistics_qty_by_line_id().get(source_line.id, source_line.product_uom_qty)
        else:
            if self.picking_id and self.picking_id.purchase_id == self.purchase_order_id:
                quantity = self.picking_id._get_purchase_logistics_qty_by_line_id().get(source_line.id, source_line.product_qty)
            else:
                quantity = self.purchase_order_id._get_purchase_logistics_qty_by_line_id().get(source_line.id, source_line.product_qty)
        return {
            "product_id": source_line.product_id.id,
            "description": source_line.name or source_line.product_id.display_name,
            "hs_code": source_line.product_id.hs_code or False,
            "quantity": quantity,
            "uom_id": source_line.product_uom_id.id,
            "unit_value": source_line.price_unit,
            "source_sale_order_line_id": source_line.id if is_sale else False,
            "source_purchase_order_line_id": source_line.id if not is_sale else False,
        }

    def _sync_product_lines_from_source(self):
        ProductLine = self.env["shipment.portal.product.line"]
        for record in self:
            source_order = record._get_source_order()
            if not source_order:
                auto_lines = record.product_line_ids.filtered(
                    lambda line: line.source_sale_order_line_id or line.source_purchase_order_line_id
                )
                if auto_lines:
                    auto_lines.unlink()
                continue
            source_lines = record._get_source_order_lines()
            if record.sale_order_id:
                existing_by_source = {
                    line.source_sale_order_line_id.id: line
                    for line in record.product_line_ids.filtered("source_sale_order_line_id")
                }
                source_line_ids = set(source_lines.ids)
                stale_lines = record.product_line_ids.filtered(
                    lambda line: (
                        line.source_sale_order_line_id
                        and line.source_sale_order_line_id.id not in source_line_ids
                    )
                    or line.source_purchase_order_line_id
                )
            else:
                existing_by_source = {
                    line.source_purchase_order_line_id.id: line
                    for line in record.product_line_ids.filtered("source_purchase_order_line_id")
                }
                source_line_ids = set(source_lines.ids)
                stale_lines = record.product_line_ids.filtered(
                    lambda line: (
                        line.source_purchase_order_line_id
                        and line.source_purchase_order_line_id.id not in source_line_ids
                    )
                    or line.source_sale_order_line_id
                )

            for source_line in source_lines:
                vals = record._prepare_product_line_vals_from_source_line(source_line)
                existing_line = existing_by_source.get(source_line.id)
                if existing_line:
                    existing_line.write(vals)
                else:
                    ProductLine.create(dict(vals, shipment_id=record.id))

            if stale_lines:
                stale_lines.unlink()

    def _prepare_charge_line_vals_from_picking_charge(self, source_charge):
        self.ensure_one()
        return {
            "sequence": source_charge.sequence,
            "source_picking_id": source_charge.picking_id.id,
            "charge_product_tmpl_id": source_charge.charge_product_tmpl_id.id,
            "description": source_charge.description,
            "quantity": source_charge.quantity,
            "uom_id": source_charge.uom_id.id,
            "price_unit": source_charge.price_unit,
            "tax_ids": [(6, 0, source_charge.tax_ids.ids)],
            "source_picking_charge_id": source_charge.id,
        }

    def _sync_charge_lines_from_source_pickings(self):
        ChargeLine = self.env["shipment.portal.charge.line"]
        for record in self:
            source_order = record._get_source_order()
            if not source_order:
                auto_lines = record.charge_line_ids.filtered("source_picking_charge_id")
                if auto_lines:
                    auto_lines.unlink()
                continue
            source_charges = record._get_source_pickings().mapped("logistics_charge_line_ids")
            existing_by_source = {
                line.source_picking_charge_id.id: line
                for line in record.charge_line_ids.filtered("source_picking_charge_id")
            }
            source_charge_ids = set(source_charges.ids)
            stale_lines = record.charge_line_ids.filtered(
                lambda line: line.source_picking_charge_id and line.source_picking_charge_id.id not in source_charge_ids
            )

            for source_charge in source_charges:
                vals = record._prepare_charge_line_vals_from_picking_charge(source_charge)
                existing_line = existing_by_source.get(source_charge.id)
                if existing_line:
                    existing_line.write(vals)
                else:
                    ChargeLine.create(dict(vals, shipment_id=record.id))

            if stale_lines:
                stale_lines.unlink()

    @api.depends("invoice_ids.payment_state")
    def _compute_payment_status(self):
        for record in self:
            if not record.invoice_ids:
                record.payment_status = "no_invoice"
                continue
            payment_states = set(record.invoice_ids.mapped("payment_state"))
            if payment_states.issubset({"paid", "in_payment"}):
                record.payment_status = "paid"
            elif "partial" in payment_states:
                record.payment_status = "partial"
            else:
                record.payment_status = "not_paid"

    @api.constrains("etd", "eta")
    def _check_shipment_dates(self):
        for record in self:
            if record.etd and record.eta and record.eta < record.etd:
                raise ValidationError(_("ETA cannot be earlier than ETD."))

    def _sync_invoice_links(self):
        for record in self:
            if record.invoice_ids:
                record.invoice_ids.write({"shipment_id": record.id})
            stale_invoices = self.env["account.move"].search(
                [("shipment_id", "=", record.id), ("id", "not in", record.invoice_ids.ids)]
            )
            if stale_invoices:
                stale_invoices.write({"shipment_id": False})

    def _apply_update_stamps(self):
        if self.env.context.get("skip_shipment_stamps"):
            return
        stamped_self = self.with_context(skip_shipment_stamps=True)
        super(ShipmentPortalRecord, stamped_self).write(
            {
                "updated_by_sales": self.env.user.id,
                "updated_by_logistics": self.env.user.id,
            }
        )

    @api.model_create_multi
    def create(self, vals_list):
        sequence = self.env["ir.sequence"]
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = sequence.next_by_code("shipment.portal.record") or _("New")
        records = super().create(vals_list)
        records._sync_invoice_links()
        records._sync_product_lines_from_source()
        records._sync_charge_lines_from_source_pickings()
        records._apply_update_stamps()
        return records

    def write(self, vals):
        result = super().write(vals)
        if "invoice_ids" in vals:
            self._sync_invoice_links()
        if {"sale_order_id", "purchase_order_id", "picking_id"} & set(vals):
            self._sync_product_lines_from_source()
            self._sync_charge_lines_from_source_pickings()
        self._apply_update_stamps()
        return result

    def unlink(self):
        for record in self:
            if record.state != "draft":
                raise UserError(_("Only draft shipments can be deleted."))
        return super().unlink()

    def action_send_to_customer(self):
        self.write({"state": "sent_to_customer"})

    def action_complete(self):
        self.write({"state": "completed"})

    def action_reset_to_draft(self):
        self.write({"state": "draft"})

    def action_print_logistics_checklist(self):
        return self.env.ref("customs_logistics_manager.action_report_logistics_summary").report_action(self)

    def action_open_sale_order(self):
        self.ensure_one()
        if not self.sale_order_id:
            raise UserError(_("No sale order is linked to this shipment yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Sale Order"),
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": self.sale_order_id.id,
        }

    def action_open_purchase_order(self):
        self.ensure_one()
        if not self.purchase_order_id:
            raise UserError(_("No purchase order is linked to this shipment yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Purchase Order"),
            "res_model": "purchase.order",
            "view_mode": "form",
            "res_id": self.purchase_order_id.id,
        }

    def action_open_customs_audit_logs(self):
        self.ensure_one()
        if not self.customs_audit_log_ids:
            raise UserError(_("No customs audit logs are linked to this shipment yet."))
        action = self.env.ref("customs_logistics_manager.action_customs_audit_log").read()[0]
        action["domain"] = [("id", "in", self.customs_audit_log_ids.ids)]
        if len(self.customs_audit_log_ids) == 1:
            action["view_mode"] = "form"
            action["res_id"] = self.customs_audit_log_ids.id
        return action

    def action_open_boe_logs(self):
        self.ensure_one()
        if not self.boe_log_ids:
            raise UserError(_("No BOE logs are linked to this shipment yet."))
        direction = "export" if self.sale_order_id else "import" if self.purchase_order_id else False
        if not direction:
            direction = self.env["boe.log"]._get_boe_action_direction(self.boe_log_ids)
        return self.env["boe.log"]._get_boe_window_action(self.boe_log_ids, direction=direction)

    def action_open_gatepasses(self):
        self.ensure_one()
        if not self.gatepass_ids:
            raise UserError(_("No gatepasses are linked to this shipment yet."))
        action = self.env.ref("customs_logistics_manager.action_local_gatepass_log").read()[0]
        action["domain"] = [("id", "in", self.gatepass_ids.ids)]
        if len(self.gatepass_ids) == 1:
            action["view_mode"] = "form"
            action["res_id"] = self.gatepass_ids.id
        return action

    def _get_logistics_document_schema_xmlid(self):
        return "customs_logistics_manager.documents_folder_shipment"

    def _get_document_partner(self):
        self.ensure_one()
        return self.partner_id

class ShipmentPortalProductLine(models.Model):
    _name = "shipment.portal.product.line"
    _description = "Shipment Product Line"
    _order = "id"
    _check_company_auto = True

    shipment_id = fields.Many2one(
        "shipment.portal.record",
        string="Shipment",
        required=True,
        ondelete="cascade",
        check_company=True,
        index=True,
    )
    company_id = fields.Many2one(related="shipment_id.company_id", store=True, index=True)
    currency_id = fields.Many2one(related="shipment_id.currency_id", store=True)
    product_id = fields.Many2one("product.product", string="Product", required=True)
    description = fields.Char(string="Description")
    hs_code = fields.Char(string="HS Code")
    quantity = fields.Float(string="Quantity", default=1.0)
    uom_id = fields.Many2one("uom.uom", string="Unit of Measure")
    unit_value = fields.Monetary(string="Unit Value", currency_field="currency_id")
    total_value = fields.Monetary(
        string="Total Value",
        currency_field="currency_id",
        compute="_compute_total_value",
        store=True,
    )
    source_sale_order_line_id = fields.Many2one(
        "sale.order.line",
        string="Source Sale Order Line",
        ondelete="set null",
        check_company=True,
    )
    source_purchase_order_line_id = fields.Many2one(
        "purchase.order.line",
        string="Source Purchase Order Line",
        ondelete="set null",
        check_company=True,
    )

    @api.depends("quantity", "unit_value")
    def _compute_total_value(self):
        for record in self:
            record.total_value = record.quantity * record.unit_value

    @api.onchange("product_id")
    def _onchange_product_id(self):
        for record in self:
            if not record.product_id:
                continue
            record.description = record.description or record.product_id.display_name
            record.hs_code = record.product_id.hs_code or False
            record.uom_id = record.product_id.uom_id

    @api.constrains("quantity", "unit_value")
    def _check_values(self):
        for record in self:
            if record.quantity < 0 or record.unit_value < 0:
                raise ValidationError(_("Quantity and unit value must be zero or greater."))


class ShipmentPortalChargeLine(models.Model):
    _name = "shipment.portal.charge.line"
    _description = "Shipment Charge Line"
    _order = "sequence, id"
    _check_company_auto = True

    sequence = fields.Integer(default=10)
    shipment_id = fields.Many2one(
        "shipment.portal.record",
        string="Shipment",
        required=True,
        ondelete="cascade",
        check_company=True,
        index=True,
    )
    company_id = fields.Many2one(related="shipment_id.company_id", store=True, index=True)
    currency_id = fields.Many2one(related="shipment_id.currency_id", store=True)
    source_picking_id = fields.Many2one(
        "stock.picking",
        string="Transfer",
        ondelete="set null",
        check_company=True,
    )
    source_picking_charge_id = fields.Many2one(
        "stock.picking.logistics.charge",
        string="Source Picking Charge",
        ondelete="set null",
        check_company=True,
    )
    charge_product_tmpl_id = fields.Many2one(
        "product.template",
        string="Charge",
        required=True,
        check_company=True,
    )
    product_id = fields.Many2one(
        "product.product",
        string="Product Variant",
        related="charge_product_tmpl_id.product_variant_id",
        store=True,
        readonly=True,
    )
    description = fields.Char(string="Description", required=True)
    quantity = fields.Float(string="Quantity", default=1.0)
    uom_id = fields.Many2one("uom.uom", string="Unit of Measure")
    price_unit = fields.Monetary(string="Unit Price", currency_field="currency_id")
    tax_ids = fields.Many2many(
        "account.tax",
        "shipment_portal_charge_line_tax_rel",
        "charge_line_id",
        "tax_id",
        string="Taxes",
    )
    amount_subtotal = fields.Monetary(
        string="Subtotal",
        currency_field="currency_id",
        compute="_compute_amount_total",
        store=True,
    )
    amount_tax = fields.Monetary(
        string="Tax",
        currency_field="currency_id",
        compute="_compute_amount_total",
        store=True,
    )
    amount_total = fields.Monetary(
        string="Total",
        currency_field="currency_id",
        compute="_compute_amount_total",
        store=True,
    )

    @api.depends("quantity", "price_unit", "tax_ids")
    def _compute_amount_total(self):
        for record in self:
            partner = record.shipment_id.partner_id or record.shipment_id.company_id.partner_id
            taxes_res = record.tax_ids.compute_all(
                record.price_unit,
                currency=record.currency_id,
                quantity=record.quantity,
                product=record.product_id,
                partner=partner,
            )
            record.amount_subtotal = taxes_res["total_excluded"]
            record.amount_tax = taxes_res["total_included"] - taxes_res["total_excluded"]
            record.amount_total = taxes_res["total_included"]

    @api.constrains("quantity", "price_unit")
    def _check_values(self):
        for record in self:
            if record.quantity < 0 or record.price_unit < 0:
                raise ValidationError(_("Charge quantity and unit price must be zero or greater."))
