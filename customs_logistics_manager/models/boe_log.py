from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .logistics_constants import SHIPMENT_TYPES


class BoeLog(models.Model):
    _name = "boe.log"
    _description = "Bill of Entry / Exit Log"
    _inherit = ["mail.thread", "mail.activity.mixin", "logistics.documents.mixin"]
    _order = "boe_date desc, id desc"
    _check_company_auto = True

    name = fields.Char(
        string="BOE Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
        index=True,
        tracking=True,
    )
    boe_type_id = fields.Many2one(
        "boe.type",
        string="BOE Type",
        required=True,
        default=lambda self: self._default_boe_type_id(),
        tracking=True,
        index=True,
        domain="[('active', '=', True)]",
    )
    boe_type = fields.Char(
        string="BOE Type Code",
        tracking=True,
        index=True,
        help="Legacy BOE code kept for backward compatibility.",
    )
    boe_direction = fields.Selection(
        related="boe_type_id.boe_direction",
        string="BOE Direction",
        readonly=True,
    )
    boe_number = fields.Char(string="BOE Number", required=True, index=True, tracking=True)
    boe_date = fields.Date(
        string="BOE Date",
        default=fields.Date.context_today,
        required=True,
        tracking=True,
        index=True,
    )
    customs_authority = fields.Char(string="Customs Authority", tracking=True)
    incoterm_id = fields.Many2one("account.incoterms", string="Incoterm", tracking=True)
    incoterm_location = fields.Char(string="Incoterm Location", tracking=True)
    shipment_type = fields.Selection(selection=SHIPMENT_TYPES, string="Shipment Type", tracking=True)
    product_ids = fields.One2many("boe.log.line", "boe_id", string="Line Items")
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    customs_broker_id = fields.Many2one("res.partner", string="Customs Broker", tracking=True)
    port_of_entry = fields.Char(string="Port of Entry", tracking=True)
    port_of_exit = fields.Char(string="Port of Exit", tracking=True)
    vessel_name = fields.Char(string="Vessel Name", tracking=True)
    flight_number = fields.Char(string="Flight Number", tracking=True)
    vehicle_number = fields.Char(string="Vehicle Number", tracking=True)
    driver_name = fields.Char(string="Driver Name", tracking=True)
    bl_number = fields.Char(string="Bill of Lading Number", tracking=True)
    container_numbers = fields.Text(string="Container Numbers")
    remarks = fields.Text(string="Remarks")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("closed", "Closed"),
        ],
        string="Status",
        default="draft",
        required=True,
        copy=False,
        tracking=True,
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
        index=True,
    )
    shipment_id = fields.Many2one(
        "shipment.portal.record",
        string="Shipment",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    picking_id = fields.Many2one(
        "stock.picking",
        string="Transfer",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    sale_order_id = fields.Many2one(
        "sale.order",
        string="Sale Order",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    purchase_order_id = fields.Many2one(
        "purchase.order",
        string="Purchase Order",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    invoice_id = fields.Many2one(
        "account.move",
        string="Invoice / Bill",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    related_audit_log_ids = fields.Many2many(
        "customs.audit.log",
        "boe_audit_log_rel",
        "boe_id",
        "audit_id",
        string="Related Audit Logs",
    )
    audit_log_count = fields.Integer(
        string="Audit Log Count",
        compute="_compute_audit_log_count",
    )

    _number_company_uniq = models.Constraint(
        "unique(boe_number, company_id)",
        "The BOE number must be unique per company.",
    )

    @api.model
    def _default_boe_type_id(self):
        default_direction = self.env.context.get("default_boe_direction", "export")
        return self.env["boe.type"].sudo()._get_default_type(default_direction).id

    @api.depends("related_audit_log_ids")
    def _compute_audit_log_count(self):
        for record in self:
            record.audit_log_count = len(record.related_audit_log_ids)

    def init(self):
        cr = self.env.cr
        boe_type_model = self.env["boe.type"].sudo()
        boe_type_model._ensure_default_types()
        export_type = boe_type_model._get_default_type("export")
        import_type = boe_type_model._get_default_type("import")
        for legacy_code, type_record in [
            ("jafza_to_export", export_type),
            ("jafza_to_import", import_type),
        ]:
            if type_record:
                cr.execute(
                    """
                    UPDATE boe_log
                       SET boe_type_id = %s
                     WHERE boe_type_id IS NULL
                       AND boe_type = %s
                    """,
                    [type_record.id, legacy_code],
                )
        if export_type:
            cr.execute(
                """
                UPDATE boe_log
                   SET boe_type_id = %s
                 WHERE boe_type_id IS NULL
                """,
                [export_type.id],
            )
        cr.execute(
            """
            UPDATE boe_log
               SET boe_type = COALESCE(
                   boe_type,
                   (SELECT legacy_code FROM boe_type WHERE id = boe_type_id),
                   (SELECT name FROM boe_type WHERE id = boe_type_id)
               )
             WHERE boe_type IS NULL
               AND boe_type_id IS NOT NULL
            """
        )

    def _get_boe_type_record(self):
        self.ensure_one()
        boe_type_model = self.env["boe.type"].sudo()
        if self.boe_type_id:
            return self.boe_type_id.sudo()
        if self.boe_type:
            return boe_type_model._get_type_from_legacy_value(self.boe_type, "export")
        return boe_type_model._get_default_type("export")

    def _get_audit_movement_type_record(self):
        self.ensure_one()
        audit_type_model = self.env["audit.movement.type"].sudo()
        boe_type = self._get_boe_type_record()
        if boe_type.boe_direction == "import":
            return audit_type_model._get_purchase_trigger_type()
        return audit_type_model._get_sale_trigger_type()

    def _normalize_boe_type_vals(self, vals):
        boe_type_model = self.env["boe.type"].sudo()
        boe_type_id = vals.get("boe_type_id")
        boe_type = vals.get("boe_type")
        if boe_type_id:
            type_record = boe_type_model.browse(boe_type_id).exists()
            if type_record:
                if not vals.get("boe_type"):
                    vals["boe_type"] = type_record.legacy_code or type_record.name
        elif boe_type:
            type_record = boe_type_model._get_type_from_legacy_value(boe_type, "export")
            if type_record:
                vals["boe_type_id"] = type_record.id
                vals["boe_type"] = boe_type
        else:
            default_direction = self.env.context.get("default_boe_direction", "export")
            type_record = boe_type_model._get_default_type(default_direction)
            if type_record:
                vals["boe_type_id"] = type_record.id
                vals["boe_type"] = type_record.legacy_code or type_record.name
        return vals

    @api.model
    def _get_boe_action_direction(self, boe_logs):
        directions = {direction for direction in boe_logs.mapped("boe_direction") if direction}
        if len(directions) == 1:
            return directions.pop()
        return False

    def name_get(self):
        if self.env.context.get("show_boe_number_only"):
            return [(record.id, record.boe_number or record.name or _("New")) for record in self]
        return super().name_get()

    @api.model
    def _get_boe_window_action(self, boe_logs=None, direction=False):
        xml_id = {
            "export": "customs_logistics_manager.action_bill_of_exit_log",
            "import": "customs_logistics_manager.action_bill_of_entry_log",
        }.get(direction, "customs_logistics_manager.action_boe_log")
        action = self.env.ref(xml_id).read()[0]
        boe_logs = (boe_logs or self).exists()
        if boe_logs:
            action["domain"] = [("id", "in", boe_logs.ids)]
            if len(boe_logs) == 1:
                action["view_mode"] = "form"
                action["res_id"] = boe_logs.id
        return action

    @api.model_create_multi
    def create(self, vals_list):
        sequence = self.env["ir.sequence"]
        for vals in vals_list:
            self._normalize_boe_type_vals(vals)
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = sequence.next_by_code("boe.log") or _("New")
        records = super().create(vals_list)
        records.mapped("product_ids")._apply_direction_qty_rules()
        return records

    def write(self, vals):
        vals = dict(vals)
        self._normalize_boe_type_vals(vals)
        result = super().write(vals)
        if {"boe_type", "boe_type_id", "product_ids"} & set(vals):
            self.mapped("product_ids")._apply_direction_qty_rules()
        return result

    def unlink(self):
        for record in self:
            if record.state != "draft":
                raise UserError(_("Only draft BOE logs can be deleted."))
        return super().unlink()

    def action_submit(self):
        for record in self:
            if record.state != "draft":
                raise UserError(_("Only draft BOE logs can be submitted."))
            record.state = "submitted"

    def action_approve(self):
        for record in self:
            if record.state != "submitted":
                raise UserError(_("Only submitted BOE logs can be approved."))
            record.state = "approved"

    def action_reject(self):
        for record in self:
            if record.state not in ("draft", "submitted"):
                raise UserError(_("Only draft or submitted BOE logs can be rejected."))
            record.state = "rejected"

    def action_close(self):
        for record in self:
            if record.state != "approved":
                raise UserError(_("Only approved BOE logs can be closed."))
            record.state = "closed"

    def action_reset_to_draft(self):
        self.state = "draft"

    def action_print_report(self):
        return self.env.ref("customs_logistics_manager.action_report_boe_log").report_action(self)

    def _get_audit_movement_type(self):
        return self._get_audit_movement_type_record()

    def _prepare_audit_log_vals_from_lines(self, lines):
        self.ensure_one()
        lines = lines.sorted("id")
        first_line = lines[0]
        product = first_line.product_id
        movement_type = self._get_audit_movement_type()
        return {
            "movement_type_id": movement_type.id,
            "movement_type": movement_type.legacy_code or movement_type.name,
            "product_id": product.id,
            "product_category_id": product.categ_id.id,
            "uom_id": first_line.uom_id.id or product.uom_id.id,
            "date": self.boe_date,
            "reference_number": self.boe_number,
            "partner_id": self.customs_broker_id.id,
            "company_id": self.company_id.id,
            "currency_id": self.currency_id.id,
            "declared_value": sum(lines.mapped("total_value")),
            "hs_code": first_line.hs_code,
            "country_of_origin": first_line.country_of_origin.id,
            "remarks": _(
                "Auto-created from BOE %(boe)s for product %(product)s."
            ) % {
                "boe": self.boe_number,
                "product": product.display_name,
            },
            "source_boe_id": self.id,
            "audit_line_ids": [
                (
                    0,
                    0,
                    {
                        "date": self.boe_date,
                        "description": _(
                            "Generated from BOE %(boe)s"
                        ) % {
                            "boe": self.boe_number,
                        },
                        "inward_qty": line.inward_qty,
                        "outward_qty": line.outward_qty,
                        "reference": self.boe_number,
                    },
                )
                for line in lines
            ],
        }

    def action_generate_audit_logs(self):
        raise UserError(
            _("BOE logs are now handled separately. Create customs audit logs directly from the Customs Audit menu.")
        )

    def action_open_related_audit_logs(self):
        self.ensure_one()
        if not self.related_audit_log_ids:
            raise UserError(_("No customs audit logs are linked to this BOE yet."))
        action = self.env.ref("customs_logistics_manager.action_customs_audit_log").read()[0]
        action["domain"] = [("id", "in", self.related_audit_log_ids.ids)]
        action["context"] = {
            "search_default_group_product": 1,
            "default_source_boe_id": self.id,
        }
        if len(self.related_audit_log_ids) == 1:
            action["view_mode"] = "form"
            action["res_id"] = self.related_audit_log_ids.id
        return action

    def action_open_shipment(self):
        self.ensure_one()
        if not self.shipment_id:
            raise UserError(_("No shipment is linked to this BOE yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Shipment"),
            "res_model": "shipment.portal.record",
            "view_mode": "form",
            "res_id": self.shipment_id.id,
        }

    def action_open_sale_order(self):
        self.ensure_one()
        if not self.sale_order_id:
            raise UserError(_("No sale order is linked to this BOE yet."))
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
            raise UserError(_("No purchase order is linked to this BOE yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Purchase Order"),
            "res_model": "purchase.order",
            "view_mode": "form",
            "res_id": self.purchase_order_id.id,
        }

    def action_open_invoice(self):
        self.ensure_one()
        if not self.invoice_id:
            raise UserError(_("No invoice or bill is linked to this BOE yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Invoice / Bill"),
            "res_model": "account.move",
            "view_mode": "form",
            "res_id": self.invoice_id.id,
        }

    def _get_logistics_document_schema_xmlid(self):
        self.ensure_one()
        if self.boe_direction == "export":
            return "customs_logistics_manager.documents_folder_boe_exit"
        return "customs_logistics_manager.documents_folder_boe_entry"

    def _get_document_partner(self):
        self.ensure_one()
        return self.shipment_id.partner_id or self.customs_broker_id


class BoeLogLine(models.Model):
    _name = "boe.log.line"
    _description = "BOE Line"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id"
    _check_company_auto = True

    boe_id = fields.Many2one(
        "boe.log",
        string="BOE",
        required=True,
        ondelete="cascade",
        check_company=True,
        index=True,
    )
    company_id = fields.Many2one(related="boe_id.company_id", store=True, index=True)
    currency_id = fields.Many2one(related="boe_id.currency_id", store=True)
    product_id = fields.Many2one("product.product", string="Product", required=True, tracking=True)
    hs_code = fields.Char(string="HS Code", tracking=True)
    country_of_origin = fields.Many2one("res.country", string="Country of Origin", tracking=True)
    inward_qty = fields.Float(string="Inward Quantity", tracking=True)
    outward_qty = fields.Float(string="Outward Quantity", tracking=True)
    balance_qty = fields.Float(
        string="Balance Quantity",
        compute="_compute_balance_qty",
        store=True,
    )
    unit_value = fields.Monetary(string="Unit Value", currency_field="currency_id", tracking=True)
    total_value = fields.Monetary(
        string="Total Value",
        currency_field="currency_id",
        compute="_compute_total_value",
        store=True,
    )
    uom_id = fields.Many2one("uom.uom", string="Unit of Measure", tracking=True)

    @api.depends("inward_qty", "outward_qty")
    def _compute_balance_qty(self):
        for record in self:
            record.balance_qty = record.inward_qty - record.outward_qty

    @api.depends("inward_qty", "outward_qty", "unit_value", "boe_id.boe_type_id", "boe_id.boe_type")
    def _compute_total_value(self):
        for record in self:
            boe_type = record.boe_id._get_boe_type_record() if record.boe_id else False
            quantity = record.inward_qty if boe_type and boe_type.boe_direction == "import" else record.outward_qty
            record.total_value = quantity * record.unit_value

    @api.onchange("product_id")
    def _onchange_product_id(self):
        for record in self:
            if record.product_id:
                record.uom_id = record.product_id.uom_id

    @api.onchange("boe_id", "boe_id.boe_type_id", "boe_id.boe_type")
    def _onchange_boe_direction(self):
        self._apply_direction_qty_rules()

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._apply_direction_qty_rules()
        return records

    def write(self, vals):
        result = super().write(vals)
        if {"inward_qty", "outward_qty", "boe_id"} & set(vals):
            self._apply_direction_qty_rules()
        return result

    def _apply_direction_qty_rules(self):
        if self.env.context.get("skip_boe_direction_sync"):
            return
        for record in self.filtered("boe_id"):
            boe_type = record.boe_id._get_boe_type_record()
            if boe_type.boe_direction == "import" and record.outward_qty:
                record.with_context(skip_boe_direction_sync=True).write({"outward_qty": 0.0})
            elif boe_type.boe_direction == "export" and record.inward_qty:
                record.with_context(skip_boe_direction_sync=True).write({"inward_qty": 0.0})

    @api.constrains("inward_qty", "outward_qty", "unit_value")
    def _check_values(self):
        for record in self:
            if record.inward_qty < 0 or record.outward_qty < 0 or record.unit_value < 0:
                raise ValidationError(_("Quantities and unit value must be zero or greater."))

    def unlink(self):
        for record in self:
            if record.boe_id.state != "draft":
                raise UserError(_("You can only delete BOE lines while the BOE log is in draft."))
        return super().unlink()
