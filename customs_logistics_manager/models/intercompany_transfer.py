from odoo import _, Command, api, fields, models
from odoo.exceptions import UserError, ValidationError


class IntercompanyTransfer(models.Model):
    _name = "intercompany.transfer"
    _description = "Intercompany Transfer"
    _inherit = ["mail.thread", "mail.activity.mixin", "logistics.documents.mixin"]
    _order = "transfer_date desc, id desc"

    name = fields.Char(
        string="Transfer Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
        tracking=True,
        index=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("orders_created", "Orders Created"),
            ("cancel", "Cancelled"),
        ],
        string="Status",
        default="draft",
        copy=False,
        tracking=True,
        index=True,
    )
    transfer_date = fields.Date(
        string="Transfer Date",
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="source_company_id",
        store=True,
        index=True,
    )
    source_company_id = fields.Many2one(
        "res.company",
        string="Source Company",
        required=True,
        tracking=True,
        index=True,
    )
    destination_company_id = fields.Many2one(
        "res.company",
        string="Destination Company",
        required=True,
        tracking=True,
        index=True,
    )
    source_partner_id = fields.Many2one(
        "res.partner",
        string="Source Company Partner",
        related="source_company_id.partner_id",
        store=True,
        readonly=True,
    )
    destination_partner_id = fields.Many2one(
        "res.partner",
        string="Destination Company Partner",
        related="destination_company_id.partner_id",
        store=True,
        readonly=True,
    )
    source_location_id = fields.Many2one(
        "stock.location",
        string="Source Location",
        required=True,
        tracking=True,
    )
    destination_location_id = fields.Many2one(
        "stock.location",
        string="Destination Location",
        required=True,
        tracking=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
        tracking=True,
    )
    incoterm_id = fields.Many2one(
        "account.incoterms",
        string="Incoterm",
        tracking=True,
    )
    line_ids = fields.One2many(
        "intercompany.transfer.line",
        "transfer_id",
        string="Products",
        copy=True,
    )
    amount_total = fields.Monetary(
        string="Total Amount",
        compute="_compute_amount_total",
        currency_field="currency_id",
    )
    sale_order_id = fields.Many2one(
        "sale.order",
        string="Sale Order",
        copy=False,
        readonly=True,
    )
    purchase_order_id = fields.Many2one(
        "purchase.order",
        string="Purchase Order",
        copy=False,
        readonly=True,
    )
    sale_order_count = fields.Integer(
        string="Sale Order Count",
        compute="_compute_linked_counts",
    )
    purchase_order_count = fields.Integer(
        string="Purchase Order Count",
        compute="_compute_linked_counts",
    )
    delivery_count = fields.Integer(
        string="Delivery Count",
        compute="_compute_linked_counts",
    )
    receipt_count = fields.Integer(
        string="Receipt Count",
        compute="_compute_linked_counts",
    )
    notes = fields.Text(string="Notes")

    @api.depends("line_ids.subtotal")
    def _compute_amount_total(self):
        for record in self:
            record.amount_total = sum(record.line_ids.mapped("subtotal"))

    @api.depends("sale_order_id", "purchase_order_id", "sale_order_id.picking_ids", "purchase_order_id.picking_ids")
    def _compute_linked_counts(self):
        for record in self:
            record.sale_order_count = 1 if record.sale_order_id else 0
            record.purchase_order_count = 1 if record.purchase_order_id else 0
            record.delivery_count = len(
                record.sale_order_id.picking_ids.filtered(
                    lambda picking: picking.state != "cancel" and picking.picking_type_code == "outgoing"
                )
            )
            record.receipt_count = len(
                record.purchase_order_id.picking_ids.filtered(
                    lambda picking: picking.state != "cancel" and picking.picking_type_code == "incoming"
                )
            )

    @api.onchange("source_company_id")
    def _onchange_source_company_id(self):
        for record in self:
            if not record.source_company_id:
                continue
            default_source_location = self.env["stock.location"]._get_default_intercompany_source_location(
                record.source_company_id
            )
            if not record.source_location_id or record.source_location_id.company_id != record.source_company_id:
                record.source_location_id = default_source_location
            record.currency_id = record.source_company_id.currency_id

    @api.onchange("destination_company_id")
    def _onchange_destination_company_id(self):
        for record in self:
            if not record.destination_company_id:
                continue
            default_destination_location = self.env["stock.location"]._get_default_intercompany_destination_location(
                record.destination_company_id
            )
            if (
                not record.destination_location_id
                or record.destination_location_id.company_id != record.destination_company_id
            ):
                record.destination_location_id = default_destination_location

    @api.constrains("source_company_id", "destination_company_id")
    def _check_companies(self):
        for record in self:
            if record.source_company_id and record.source_company_id == record.destination_company_id:
                raise ValidationError(_("Source company and destination company must be different."))

    @api.constrains(
        "source_company_id",
        "destination_company_id",
        "source_location_id",
        "destination_location_id",
    )
    def _check_locations(self):
        for record in self:
            if record.source_location_id:
                if record.source_location_id.usage not in ("internal", "transit"):
                    raise ValidationError(_("Source location must be an internal or transit location."))
                if (
                    record.source_location_id.company_id
                    and record.source_company_id
                    and record.source_location_id.company_id != record.source_company_id
                ):
                    raise ValidationError(_("Source location must belong to the source company."))
            if record.destination_location_id:
                if record.destination_location_id.usage not in ("internal", "transit"):
                    raise ValidationError(_("Destination location must be an internal or transit location."))
                if (
                    record.destination_location_id.company_id
                    and record.destination_company_id
                    and record.destination_location_id.company_id != record.destination_company_id
                ):
                    raise ValidationError(_("Destination location must belong to the destination company."))

    @api.model_create_multi
    def create(self, vals_list):
        seq = self.env["ir.sequence"]
        for vals in vals_list:
            source_company = self.env["res.company"].browse(vals.get("source_company_id"))
            destination_company = self.env["res.company"].browse(vals.get("destination_company_id"))
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = seq.next_by_code("intercompany.transfer") or _("New")
            if source_company and not vals.get("source_location_id"):
                default_source_location = self.env["stock.location"]._get_default_intercompany_source_location(source_company)
                if default_source_location:
                    vals["source_location_id"] = default_source_location.id
            if destination_company and not vals.get("destination_location_id"):
                default_destination_location = self.env["stock.location"]._get_default_intercompany_destination_location(
                    destination_company
                )
                if default_destination_location:
                    vals["destination_location_id"] = default_destination_location.id
            if source_company and not vals.get("currency_id"):
                vals["currency_id"] = source_company.currency_id.id
        return super().create(vals_list)

    def write(self, vals):
        locked_fields = {
            "transfer_date",
            "source_company_id",
            "destination_company_id",
            "source_location_id",
            "destination_location_id",
            "currency_id",
            "incoterm_id",
            "line_ids",
        }
        if locked_fields & set(vals):
            locked_records = self.filtered(lambda record: record.state != "draft")
            if locked_records:
                raise UserError(_("Only draft intercompany transfers can be edited."))
        return super().write(vals)

    def unlink(self):
        for record in self:
            if record.sale_order_id or record.purchase_order_id or record.state != "draft":
                raise UserError(_("You can only delete intercompany transfers that are still in draft."))
        return super().unlink()

    def action_create_orders(self):
        self.ensure_one()
        if self.state != "draft":
            raise UserError(_("Sale and purchase orders can only be created from a draft transfer."))
        if self.sale_order_id or self.purchase_order_id:
            raise UserError(_("This intercompany transfer is already linked to a sale order and purchase order."))
        if not self.line_ids:
            raise UserError(_("Add at least one product line before creating the sale and purchase orders."))
        if not self.source_partner_id or not self.destination_partner_id:
            raise UserError(_("Both companies must have a contact partner configured before continuing."))
        sale_order = self._create_sale_order()
        purchase_order = self._create_purchase_order()
        sale_order.write({"client_order_ref": purchase_order.name})
        purchase_order.write({"partner_ref": sale_order.name})
        self.write(
            {
                "sale_order_id": sale_order.id,
                "purchase_order_id": purchase_order.id,
                "state": "orders_created",
            }
        )
        message = _("Sale Order %s and Purchase Order %s were created from this transfer.") % (
            sale_order.name,
            purchase_order.name,
        )
        self.message_post(body=message)
        sale_order.message_post(body=_("Created from intercompany transfer %s.") % self.name)
        purchase_order.message_post(body=_("Created from intercompany transfer %s.") % self.name)
        return True

    def action_cancel(self):
        for record in self:
            if record.sale_order_id or record.purchase_order_id:
                raise UserError(_("Cancel the linked sale and purchase orders separately after they are created."))
            record.state = "cancel"
        return True

    def action_reset_to_draft(self):
        for record in self:
            if record.sale_order_id or record.purchase_order_id:
                raise UserError(_("Linked sale or purchase orders already exist for this transfer."))
            record.state = "draft"
        return True

    def _get_allowed_company_ids(self):
        self.ensure_one()
        return [company.id for company in (self.source_company_id | self.destination_company_id)]

    def _get_source_warehouse(self):
        self.ensure_one()
        warehouse = self.source_location_id.warehouse_id
        if warehouse and warehouse.company_id == self.source_company_id:
            return warehouse
        warehouse = self.env["stock.warehouse"].search([("company_id", "=", self.source_company_id.id)], limit=1)
        if not warehouse:
            raise UserError(_("Configure a warehouse for %s before creating the sale order.") % self.source_company_id.display_name)
        return warehouse

    def _get_destination_picking_type(self):
        self.ensure_one()
        warehouse = self.destination_location_id.warehouse_id
        if warehouse and warehouse.company_id == self.destination_company_id and warehouse.in_type_id:
            return warehouse.in_type_id
        picking_type = (
            self.env["purchase.order"]
            .with_context(allowed_company_ids=self._get_allowed_company_ids(), company_id=self.destination_company_id.id)
            .with_company(self.destination_company_id)
            ._default_picking_type()
        )
        if not picking_type:
            raise UserError(
                _("Configure an incoming operation type for %s before creating the purchase order.")
                % self.destination_company_id.display_name
            )
        return picking_type

    def _get_sale_pricelist(self):
        self.ensure_one()
        source_company = self.source_company_id
        Pricelist = (
            self.env["product.pricelist"]
            .with_context(allowed_company_ids=self._get_allowed_company_ids())
            .with_company(source_company)
        )
        if self.currency_id:
            pricelist = Pricelist.search(
                [
                    "|",
                    ("company_id", "=", source_company.id),
                    ("company_id", "=", False),
                    ("currency_id", "=", self.currency_id.id),
                ],
                limit=1,
            )
            if pricelist:
                return pricelist
        pricelist = self.destination_partner_id.with_company(source_company).property_product_pricelist
        if pricelist:
            return pricelist
        pricelist = Pricelist.search(
            [
                "|",
                ("company_id", "=", source_company.id),
                ("company_id", "=", False),
            ],
            limit=1,
        )
        if pricelist:
            return pricelist
        raise UserError(
            _("Configure a sales pricelist for %s before creating the intercompany sale order.")
            % source_company.display_name
        )

    def _create_sale_order(self):
        self.ensure_one()
        source_company = self.source_company_id
        partner = self.destination_partner_id.with_company(source_company)
        partner_addresses = partner.address_get(["invoice", "delivery"])
        pricelist = self._get_sale_pricelist()
        fiscal_position = self.env["account.fiscal.position"].with_company(source_company)._get_fiscal_position(partner)
        order_vals = {
            "partner_id": partner.id,
            "partner_invoice_id": partner_addresses.get("invoice") or partner.id,
            "partner_shipping_id": partner_addresses.get("delivery") or partner.id,
            "date_order": fields.Datetime.now(),
            "commitment_date": fields.Datetime.to_datetime(self.transfer_date) if self.transfer_date else False,
            "company_id": source_company.id,
            "pricelist_id": pricelist.id,
            "fiscal_position_id": fiscal_position.id if fiscal_position else False,
            "payment_term_id": partner.property_payment_term_id.id,
            "warehouse_id": self._get_source_warehouse().id,
            "origin": self.name,
            "client_order_ref": self.name,
            "incoterm": self.incoterm_id.id,
            "intercompany_transfer_id": self.id,
            "intercompany_source_location_id": self.source_location_id.id,
            "intercompany_destination_location_id": self.destination_location_id.id,
            "order_line": [Command.create(self._prepare_sale_order_line_vals(line, partner, fiscal_position)) for line in self.line_ids],
        }
        return (
            self.env["sale.order"]
            .with_context(allowed_company_ids=self._get_allowed_company_ids(), default_company_id=source_company.id)
            .with_company(source_company)
            .create(order_vals)
        )

    def _create_purchase_order(self):
        self.ensure_one()
        destination_company = self.destination_company_id
        vendor = self.source_partner_id.with_company(destination_company)
        fiscal_position = self.env["account.fiscal.position"].with_company(destination_company)._get_fiscal_position(vendor)
        order_vals = {
            "partner_id": vendor.id,
            "date_order": fields.Datetime.now(),
            "company_id": destination_company.id,
            "currency_id": self.currency_id.id,
            "origin": self.name,
            "partner_ref": self.name,
            "payment_term_id": vendor.property_supplier_payment_term_id.id,
            "fiscal_position_id": fiscal_position.id if fiscal_position else False,
            "picking_type_id": self._get_destination_picking_type().id,
            "incoterm_id": self.incoterm_id.id,
            "intercompany_transfer_id": self.id,
            "intercompany_source_location_id": self.source_location_id.id,
            "intercompany_destination_location_id": self.destination_location_id.id,
            "order_line": [Command.create(self._prepare_purchase_order_line_vals(line, vendor, fiscal_position)) for line in self.line_ids],
        }
        return (
            self.env["purchase.order"]
            .with_context(allowed_company_ids=self._get_allowed_company_ids(), default_company_id=destination_company.id)
            .with_company(destination_company)
            .create(order_vals)
        )

    def _prepare_sale_order_line_vals(self, line, partner, fiscal_position):
        self.ensure_one()
        product = line.product_id.with_company(self.source_company_id)
        taxes = product.taxes_id.filtered(lambda tax: not tax.company_id or tax.company_id == self.source_company_id)
        if fiscal_position:
            taxes = fiscal_position.map_tax(taxes)
        description = (
            product.with_context(lang=partner.lang, partner_id=partner.id).get_product_multiline_description_sale()
            or line.name
            or product.display_name
        )
        return {
            "product_id": product.id,
            "name": description,
            "product_uom_qty": line.quantity,
            "product_uom_id": line.uom_id.id,
            "price_unit": line.price_unit,
            "tax_ids": [Command.set(taxes.ids)],
            "intercompany_transfer_line_id": line.id,
        }

    def _prepare_purchase_order_line_vals(self, line, vendor, fiscal_position):
        self.ensure_one()
        product = line.product_id.with_company(self.destination_company_id)
        taxes = product.supplier_taxes_id.filtered(
            lambda tax: not tax.company_id or tax.company_id == self.destination_company_id
        )
        if fiscal_position:
            taxes = fiscal_position.map_tax(taxes)
        product_lang = product.with_context(lang=vendor.lang, partner_id=vendor.id)
        description = product_lang.display_name
        if product_lang.description_purchase:
            description += "\n%s" % product_lang.description_purchase
        return {
            "product_id": product.id,
            "name": description,
            "product_qty": line.quantity,
            "product_uom_id": line.uom_id.id,
            "price_unit": line.price_unit,
            "date_planned": fields.Datetime.to_datetime(self.transfer_date) or fields.Datetime.now(),
            "tax_ids": [Command.set(taxes.ids)],
            "intercompany_transfer_line_id": line.id,
        }

    def _get_picking_action(self, pickings, action_name):
        self.ensure_one()
        if not pickings:
            raise UserError(_("No %s are linked to this transfer yet.") % action_name.lower())
        action = {
            "type": "ir.actions.act_window",
            "name": action_name,
            "res_model": "stock.picking",
            "view_mode": "list,form",
            "domain": [("id", "in", pickings.ids)],
        }
        if len(pickings) == 1:
            action.update(
                {
                    "view_mode": "form",
                    "views": [(False, "form")],
                    "res_id": pickings.id,
                }
            )
        return action

    def action_open_sale_order(self):
        self.ensure_one()
        if not self.sale_order_id:
            raise UserError(_("No sale order is linked to this transfer yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Sale Order"),
            "res_model": "sale.order",
            "view_mode": "form",
            "views": [(False, "form")],
            "res_id": self.sale_order_id.id,
        }

    def action_open_purchase_order(self):
        self.ensure_one()
        if not self.purchase_order_id:
            raise UserError(_("No purchase order is linked to this transfer yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Purchase Order"),
            "res_model": "purchase.order",
            "view_mode": "form",
            "views": [(False, "form")],
            "res_id": self.purchase_order_id.id,
        }

    def action_open_delivery_pickings(self):
        self.ensure_one()
        pickings = self.sale_order_id.picking_ids.filtered(
            lambda picking: picking.state != "cancel" and picking.picking_type_code == "outgoing"
        )
        return self._get_picking_action(pickings, _("Deliveries"))

    def action_open_receipt_pickings(self):
        self.ensure_one()
        pickings = self.purchase_order_id.picking_ids.filtered(
            lambda picking: picking.state != "cancel" and picking.picking_type_code == "incoming"
        )
        return self._get_picking_action(pickings, _("Receipts"))

    def _get_logistics_document_schema_xmlid(self):
        return "customs_logistics_manager.documents_folder_intercompany"

    def _get_document_partner(self):
        self.ensure_one()
        return self.destination_partner_id or self.source_partner_id


class IntercompanyTransferLine(models.Model):
    _name = "intercompany.transfer.line"
    _description = "Intercompany Transfer Line"
    _order = "sequence, id"

    sequence = fields.Integer(default=10)
    transfer_id = fields.Many2one(
        "intercompany.transfer",
        string="Intercompany Transfer",
        required=True,
        ondelete="cascade",
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        related="transfer_id.company_id",
        store=True,
        index=True,
        readonly=True,
    )
    source_company_id = fields.Many2one(
        "res.company",
        string="Source Company",
        related="transfer_id.source_company_id",
        store=True,
        index=True,
        readonly=True,
    )
    destination_company_id = fields.Many2one(
        "res.company",
        string="Destination Company",
        related="transfer_id.destination_company_id",
        store=True,
        index=True,
        readonly=True,
    )
    product_id = fields.Many2one(
        "product.product",
        string="Product",
        required=True,
    )
    name = fields.Text(string="Description")
    quantity = fields.Float(string="Quantity", required=True, default=1.0, digits="Product Unit of Measure")
    uom_id = fields.Many2one("uom.uom", string="Unit of Measure", required=True)
    allowed_uom_ids = fields.Many2many("uom.uom", compute="_compute_allowed_uom_ids")
    price_unit = fields.Float(string="Unit Price", digits="Product Price")
    available_qty = fields.Float(
        string="Available Qty",
        compute="_compute_stock_progress",
        digits="Product Unit of Measure",
    )
    delivered_qty = fields.Float(
        string="Delivered Qty",
        compute="_compute_stock_progress",
        digits="Product Unit of Measure",
    )
    received_qty = fields.Float(
        string="Received Qty",
        compute="_compute_stock_progress",
        digits="Product Unit of Measure",
    )
    availability_state = fields.Selection(
        [
            ("not_available", "Not Available"),
            ("partial", "Partially Available"),
            ("available", "Available"),
        ],
        string="Availability",
        compute="_compute_stock_progress",
    )
    movement_state = fields.Selection(
        [
            ("pending", "Pending"),
            ("in_transit", "In Transit"),
            ("received", "Received"),
        ],
        string="Movement Status",
        compute="_compute_stock_progress",
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        related="transfer_id.currency_id",
        readonly=True,
    )
    subtotal = fields.Monetary(
        string="Subtotal",
        compute="_compute_subtotal",
        currency_field="currency_id",
    )
    source_location_id = fields.Many2one(
        "stock.location",
        string="Source Location",
        related="transfer_id.source_location_id",
        store=True,
        readonly=True,
    )
    destination_location_id = fields.Many2one(
        "stock.location",
        string="Destination Location",
        related="transfer_id.destination_location_id",
        store=True,
        readonly=True,
    )
    sale_order_line_ids = fields.One2many(
        "sale.order.line",
        "intercompany_transfer_line_id",
        string="Sale Order Lines",
        readonly=True,
    )
    purchase_order_line_ids = fields.One2many(
        "purchase.order.line",
        "intercompany_transfer_line_id",
        string="Purchase Order Lines",
        readonly=True,
    )

    @api.depends("quantity", "price_unit")
    def _compute_subtotal(self):
        for line in self:
            line.subtotal = line.quantity * line.price_unit

    @api.depends("product_id", "product_id.uom_id", "product_id.uom_ids")
    def _compute_allowed_uom_ids(self):
        for line in self:
            line.allowed_uom_ids = line.product_id.uom_id | line.product_id.uom_ids

    @api.depends(
        "product_id",
        "uom_id",
        "quantity",
        "source_location_id",
        "sale_order_line_ids.qty_delivered",
        "sale_order_line_ids.product_uom_id",
        "purchase_order_line_ids.qty_received",
        "purchase_order_line_ids.product_uom_id",
    )
    def _compute_stock_progress(self):
        Quant = self.env["stock.quant"]
        for line in self:
            available_qty = 0.0
            delivered_qty = 0.0
            received_qty = 0.0
            availability_state = "not_available"
            movement_state = "pending"

            if line.product_id and line.uom_id and line.source_location_id:
                product = line.product_id.with_company(line.source_company_id or line.env.company)
                available_in_product_uom = Quant._get_available_quantity(
                    product,
                    line.source_location_id,
                    strict=False,
                )
                available_qty = product.uom_id._compute_quantity(
                    available_in_product_uom,
                    line.uom_id,
                    rounding_method="HALF-UP",
                )
                if line.uom_id.compare(available_qty, line.quantity) >= 0:
                    availability_state = "available"
                elif line.uom_id.compare(available_qty, 0.0) > 0:
                    availability_state = "partial"

            for sale_line in line.sale_order_line_ids:
                delivered_qty += sale_line.product_uom_id._compute_quantity(
                    sale_line.qty_delivered,
                    line.uom_id,
                    rounding_method="HALF-UP",
                )

            for purchase_line in line.purchase_order_line_ids:
                received_qty += purchase_line.product_uom_id._compute_quantity(
                    purchase_line.qty_received,
                    line.uom_id,
                    rounding_method="HALF-UP",
                )

            if line.uom_id and line.uom_id.compare(received_qty, line.quantity) >= 0:
                movement_state = "received"
            elif line.uom_id and line.uom_id.compare(delivered_qty, 0.0) > 0:
                movement_state = "in_transit"

            line.available_qty = available_qty
            line.delivered_qty = delivered_qty
            line.received_qty = received_qty
            line.availability_state = availability_state
            line.movement_state = movement_state

    @api.onchange("product_id")
    def _onchange_product_id(self):
        for line in self:
            if not line.product_id:
                continue
            source_company = line.transfer_id.source_company_id or line.env.company
            product = line.product_id.with_company(source_company)
            line.uom_id = product.uom_id
            line.name = product.display_name
            line.price_unit = product.list_price

    @api.constrains("quantity")
    def _check_quantity(self):
        for line in self:
            if line.quantity <= 0:
                raise ValidationError(_("Product quantities must be greater than zero."))
