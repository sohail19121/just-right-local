from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class CustomsAuditLog(models.Model):
    _name = "customs.audit.log"
    _description = "Customs Audit Log"
    _inherit = ["mail.thread", "mail.activity.mixin", "logistics.documents.mixin"]
    _order = "date desc, id desc"
    _check_company_auto = True
    _rec_name = "name"

    name = fields.Char(
        string="Audit Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
        index=True,
        tracking=True,
    )
    movement_type_id = fields.Many2one(
        "audit.movement.type",
        string="Movement Type",
        required=True,
        tracking=True,
        index=True,
        domain="[('active', '=', True)]",
    )
    movement_type = fields.Char(
        string="Movement Type Code",
        tracking=True,
        index=True,
        help="Legacy movement code kept for backward compatibility.",
    )
    product_id = fields.Many2one(
        "product.product",
        string="Primary Product",
        tracking=True,
        index=True,
    )
    product_ids = fields.Many2many(
        "product.product",
        string="Products",
        compute="_compute_products",
        store=True,
    )
    product_category_id = fields.Many2one(
        "product.category",
        string="Product Category",
        tracking=True,
        index=True,
    )
    uom_id = fields.Many2one(
        "uom.uom",
        string="Unit of Measure",
        tracking=True,
    )
    date = fields.Date(
        string="Movement Date",
        default=fields.Date.context_today,
        required=True,
        index=True,
        tracking=True,
    )
    reference_number = fields.Char(
        string="Reference Number",
        index=True,
        tracking=True,
        help="Customs reference number or Bill of Entry number.",
    )
    partner_id = fields.Many2one("res.partner", string="Supplier / Customer", tracking=True)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    declared_value = fields.Monetary(string="Declared Value", currency_field="currency_id", tracking=True)
    hs_code = fields.Char(string="HS Code", tracking=True)
    country_of_origin = fields.Many2one("res.country", string="Country of Origin", tracking=True)
    customs_officer = fields.Char(string="Customs Officer", tracking=True)
    remarks = fields.Text(string="Remarks")
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirmed", "Confirmed"),
            ("audited", "Audited"),
            ("closed", "Closed"),
        ],
        string="Status",
        default="draft",
        required=True,
        copy=False,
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
    charge_line_ids = fields.One2many(
        related="shipment_id.charge_line_ids",
        string="Charges",
        readonly=True,
    )
    charge_currency_id = fields.Many2one(
        "res.currency",
        related="shipment_id.currency_id",
        string="Charge Currency",
        readonly=True,
    )
    charge_untaxed_amount = fields.Monetary(
        related="shipment_id.charge_untaxed_amount",
        string="Untaxed Amount",
        currency_field="charge_currency_id",
        readonly=True,
    )
    charge_tax_amount = fields.Monetary(
        related="shipment_id.charge_tax_amount",
        string="Taxes",
        currency_field="charge_currency_id",
        readonly=True,
    )
    charge_total = fields.Monetary(
        related="shipment_id.charge_total",
        string="Total Charges",
        currency_field="charge_currency_id",
        readonly=True,
    )
    picking_id = fields.Many2one(
        "stock.picking",
        string="Transfer",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    product_line_ids = fields.One2many(
        "customs.audit.log.product.line",
        "audit_id",
        string="Product Lines",
    )
    audit_line_ids = fields.One2many("customs.audit.log.line", "audit_id", string="Line Items")
    source_boe_id = fields.Many2one(
        "boe.log",
        string="Source BOE",
        ondelete="set null",
        check_company=True,
        index=True,
        tracking=True,
    )
    source_sale_order_id = fields.Many2one(
        "sale.order",
        string="Sale Order",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    source_purchase_order_id = fields.Many2one(
        "purchase.order",
        string="Purchase Order",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    source_invoice_id = fields.Many2one(
        "account.move",
        string="Invoice / Bill",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    gatepass_ids = fields.One2many(
        "local.gatepass.log",
        "audit_log_id",
        string="Gatepasses",
    )
    gatepass_count = fields.Integer(
        string="Gatepass Count",
        compute="_compute_gatepass_count",
    )
    line_count = fields.Integer(compute="_compute_line_count", string="Line Count")
    product_line_count = fields.Integer(compute="_compute_product_line_count", string="Product Count")

    _reference_product_company_uniq = models.Constraint(
        "unique(reference_number, product_id, company_id)",
        "The customs reference number must be unique per product and company.",
    )

    @api.depends(
        "product_id",
        "product_id.display_name",
        "product_line_ids.product_id",
        "product_line_ids.product_id.display_name",
    )
    def _compute_products(self):
        for record in self:
            products = record.product_line_ids.mapped("product_id") | record.product_id
            record.product_ids = products

    @api.depends("audit_line_ids")
    def _compute_line_count(self):
        for record in self:
            record.line_count = len(record.audit_line_ids)

    @api.depends("product_line_ids")
    def _compute_product_line_count(self):
        for record in self:
            record.product_line_count = len(record.product_line_ids)

    @api.depends("gatepass_ids")
    def _compute_gatepass_count(self):
        for record in self:
            record.gatepass_count = len(record.gatepass_ids)

    @api.onchange("product_id")
    def _onchange_product_id(self):
        for record in self:
            if not record.product_id:
                continue
            record.product_category_id = record.product_id.categ_id
            record.uom_id = record.product_id.uom_id

    @api.onchange("product_line_ids")
    def _onchange_product_line_ids(self):
        self._sync_from_product_lines()

    @api.constrains("product_id", "product_line_ids")
    def _check_products(self):
        for record in self:
            if not record.product_id and not record.product_line_ids:
                raise ValidationError(
                    _("Add at least one product line or choose a primary product on the audit log.")
                )

    def init(self):
        cr = self.env.cr
        movement_type_model = self.env["audit.movement.type"].sudo()
        movement_type_model._ensure_default_types()
        sale_type = movement_type_model._get_sale_trigger_type()
        purchase_type = movement_type_model._get_purchase_trigger_type()
        mainland_in_type = movement_type_model._get_type_by_legacy_code("mainland_to_jafza", "inward")
        mainland_out_type = movement_type_model._get_type_by_legacy_code("jafza_to_mainland", "outward")
        for legacy_code, type_record in [
            ("import_to_jafza", purchase_type),
            ("mainland_to_jafza", mainland_in_type),
            ("jafza_to_mainland", mainland_out_type),
            ("jafza_to_export", sale_type),
        ]:
            if type_record:
                cr.execute(
                    """
                    UPDATE customs_audit_log
                       SET movement_type_id = %s
                     WHERE movement_type_id IS NULL
                       AND movement_type = %s
                    """,
                    [type_record.id, legacy_code],
                )
        if sale_type:
            cr.execute(
                """
                UPDATE customs_audit_log
                   SET movement_type_id = %s,
                       movement_type = %s
                 WHERE source_sale_order_id IS NOT NULL
                """,
                [sale_type.id, sale_type.legacy_code or sale_type.name],
            )
        if purchase_type:
            cr.execute(
                """
                UPDATE customs_audit_log
                   SET movement_type_id = %s,
                       movement_type = %s
                 WHERE source_purchase_order_id IS NOT NULL
                """,
                [purchase_type.id, purchase_type.legacy_code or purchase_type.name],
            )
        if mainland_out_type:
            cr.execute(
                """
                UPDATE customs_audit_log
                   SET movement_type_id = %s
                 WHERE movement_type_id IS NULL
                """,
                [mainland_out_type.id],
            )
        cr.execute(
            """
            UPDATE customs_audit_log
               SET movement_type = COALESCE(
                   movement_type,
                   (SELECT legacy_code FROM audit_movement_type WHERE id = movement_type_id),
                   (SELECT name FROM audit_movement_type WHERE id = movement_type_id)
               )
             WHERE movement_type IS NULL
               AND movement_type_id IS NOT NULL
            """
        )
        cr.execute("ALTER TABLE customs_audit_log DROP COLUMN IF EXISTS inward_qty")
        cr.execute("ALTER TABLE customs_audit_log DROP COLUMN IF EXISTS outward_qty")
        cr.execute("ALTER TABLE customs_audit_log DROP COLUMN IF EXISTS balance_qty")

    def _get_movement_type_record(self):
        self.ensure_one()
        movement_type_model = self.env["audit.movement.type"].sudo()
        if self.movement_type_id:
            return self.movement_type_id.sudo()
        if self.movement_type:
            return movement_type_model._get_type_from_legacy_value(self.movement_type, "outward")
        if self.source_sale_order_id:
            return movement_type_model._get_sale_trigger_type()
        if self.source_purchase_order_id:
            return movement_type_model._get_purchase_trigger_type()
        return movement_type_model._get_default_type("outward")

    def _set_movement_type_vals(self, vals, type_record):
        if type_record:
            vals["movement_type_id"] = type_record.id
            vals["movement_type"] = type_record.legacy_code or type_record.name
        return vals

    def _normalize_movement_type_vals(self, vals):
        movement_type_model = self.env["audit.movement.type"].sudo()
        movement_type_id = vals.get("movement_type_id")
        movement_type = vals.get("movement_type")
        if movement_type_id:
            type_record = movement_type_model.browse(movement_type_id).exists()
            return self._set_movement_type_vals(vals, type_record)
        if movement_type:
            type_record = movement_type_model._get_type_from_legacy_value(movement_type, "outward")
            return self._set_movement_type_vals(vals, type_record)
        return vals

    def _apply_source_movement_type_vals(self, vals):
        movement_type_model = self.env["audit.movement.type"].sudo()
        if vals.get("source_sale_order_id"):
            return self._set_movement_type_vals(vals, movement_type_model._get_sale_trigger_type())
        if vals.get("source_purchase_order_id"):
            return self._set_movement_type_vals(vals, movement_type_model._get_purchase_trigger_type())
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        sequence = self.env["ir.sequence"]
        for vals in vals_list:
            self._normalize_movement_type_vals(vals)
            if "movement_type_id" not in vals and "movement_type" not in vals:
                self._apply_source_movement_type_vals(vals)
            if "movement_type_id" not in vals and "movement_type" not in vals:
                self._set_movement_type_vals(
                    vals,
                    self.env["audit.movement.type"].sudo()._get_default_type("outward"),
                )
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = sequence.next_by_code("customs.audit.log") or _("New")
            if vals.get("product_id") and not vals.get("product_category_id"):
                product = self.env["product.product"].browse(vals["product_id"])
                vals["product_category_id"] = product.categ_id.id
                vals["uom_id"] = vals.get("uom_id") or product.uom_id.id
        records = super().create(vals_list)
        records._sync_from_product_lines()
        return records

    def write(self, vals):
        vals = dict(vals)
        explicit_type = "movement_type_id" in vals or "movement_type" in vals
        source_changed = "source_sale_order_id" in vals or "source_purchase_order_id" in vals
        if explicit_type:
            self._normalize_movement_type_vals(vals)
        elif source_changed:
            self._apply_source_movement_type_vals(vals)
        if vals.get("product_id") and not vals.get("product_category_id"):
            product = self.env["product.product"].browse(vals["product_id"])
            vals.setdefault("product_category_id", product.categ_id.id)
            vals.setdefault("uom_id", product.uom_id.id)
        result = super().write(vals)
        if not self.env.context.get("skip_product_line_sync"):
            self._sync_from_product_lines()
        return result

    def unlink(self):
        for record in self:
            if record.state != "draft":
                raise UserError(_("Only draft customs audit logs can be deleted."))
        return super().unlink()

    def _sync_from_product_lines(self):
        if self.env.context.get("skip_product_line_sync"):
            return
        many2one_fields = {
            "product_id": "product.product",
            "product_category_id": "product.category",
            "uom_id": "uom.uom",
            "country_of_origin": "res.country",
        }
        for record in self:
            if not record.product_line_ids:
                continue
            first_line = record.product_line_ids[0]
            update_vals = {
                "declared_value": sum(record.product_line_ids.mapped("total_value")),
            }
            if len(record.product_line_ids) == 1:
                update_vals.update(
                    {
                        "product_id": first_line.product_id.id,
                        "product_category_id": first_line.product_category_id.id or first_line.product_id.categ_id.id,
                        "uom_id": first_line.uom_id.id or first_line.product_id.uom_id.id,
                        "hs_code": first_line.hs_code,
                        "country_of_origin": first_line.country_of_origin.id,
                    }
                )
            else:
                update_vals.update(
                    {
                        "product_id": False,
                        "product_category_id": False,
                        "uom_id": False,
                        "hs_code": False,
                        "country_of_origin": False,
                    }
                )
            if record.id:
                record.with_context(skip_product_line_sync=True).write(update_vals)
            else:
                for field_name, value in update_vals.items():
                    if field_name in many2one_fields:
                        record[field_name] = self.env[many2one_fields[field_name]].browse(value) if value else False
                    else:
                        record[field_name] = value

    def _change_state(self, new_state):
        allowed = {
            "draft": {"confirmed"},
            "confirmed": {"audited", "draft"},
            "audited": {"closed", "draft"},
            "closed": {"draft"},
        }
        for record in self:
            if new_state not in allowed.get(record.state, set()):
                raise UserError(
                    _("You cannot move audit log %s from %s to %s.")
                    % (record.display_name, record.state, new_state)
                )
            record.state = new_state
        return True

    def action_confirm(self):
        self._change_state("confirmed")

    def action_mark_audited(self):
        self._change_state("audited")

    def action_close(self):
        self._change_state("closed")

    def action_reset_to_draft(self):
        self.filtered(lambda record: record.state != "draft").state = "draft"

    def action_print_report(self):
        return self.env.ref("customs_logistics_manager.action_report_customs_audit_log").report_action(self)

    def action_open_shipment(self):
        self.ensure_one()
        if not self.shipment_id:
            raise UserError(_("No shipment is linked to this customs audit log yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Shipment"),
            "res_model": "shipment.portal.record",
            "view_mode": "form",
            "res_id": self.shipment_id.id,
        }

    def action_open_sale_order(self):
        self.ensure_one()
        if not self.source_sale_order_id:
            raise UserError(_("No sale order is linked to this customs audit log yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Sale Order"),
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": self.source_sale_order_id.id,
        }

    def action_open_purchase_order(self):
        self.ensure_one()
        if not self.source_purchase_order_id:
            raise UserError(_("No purchase order is linked to this customs audit log yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Purchase Order"),
            "res_model": "purchase.order",
            "view_mode": "form",
            "res_id": self.source_purchase_order_id.id,
        }

    def action_open_source_boe(self):
        self.ensure_one()
        if not self.source_boe_id:
            raise UserError(_("No BOE is linked to this customs audit log yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("BOE"),
            "res_model": "boe.log",
            "view_mode": "form",
            "res_id": self.source_boe_id.id,
        }

    def action_open_source_invoice(self):
        self.ensure_one()
        if not self.source_invoice_id:
            raise UserError(_("No invoice or bill is linked to this customs audit log yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Invoice / Bill"),
            "res_model": "account.move",
            "view_mode": "form",
            "res_id": self.source_invoice_id.id,
        }

    def action_open_gatepasses(self):
        self.ensure_one()
        if not self.gatepass_ids:
            raise UserError(_("No gatepass is linked to this customs audit log yet."))
        action = self.env.ref("customs_logistics_manager.action_local_gatepass_log").read()[0]
        action["domain"] = [("id", "in", self.gatepass_ids.ids)]
        if len(self.gatepass_ids) == 1:
            action["view_mode"] = "form"
            action["res_id"] = self.gatepass_ids.id
        return action

    def _get_logistics_document_schema_xmlid(self):
        return "customs_logistics_manager.documents_folder_audit"

    def _get_document_partner(self):
        self.ensure_one()
        return self.partner_id


class CustomsAuditLogProductLine(models.Model):
    _name = "customs.audit.log.product.line"
    _description = "Customs Audit Product Line"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id"
    _check_company_auto = True

    audit_id = fields.Many2one(
        "customs.audit.log",
        string="Audit Log",
        required=True,
        ondelete="cascade",
        check_company=True,
        index=True,
    )
    company_id = fields.Many2one(related="audit_id.company_id", store=True, index=True)
    currency_id = fields.Many2one(related="audit_id.currency_id", store=True)
    product_id = fields.Many2one("product.product", string="Product", required=True, tracking=True)
    description = fields.Char(string="Description", tracking=True)
    product_category_id = fields.Many2one("product.category", string="Product Category", tracking=True)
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

    @api.depends("inward_qty", "unit_value")
    def _compute_total_value(self):
        for record in self:
            record.total_value = record.inward_qty * record.unit_value

    @api.onchange("product_id")
    def _onchange_product_id(self):
        for record in self:
            if record.product_id:
                record.description = record.description or record.product_id.display_name
                record.product_category_id = record.product_id.categ_id
                record.hs_code = record.hs_code or record.product_id.hs_code or False
                record.uom_id = record.product_id.uom_id

    @api.constrains("inward_qty", "outward_qty", "unit_value")
    def _check_values(self):
        for record in self:
            if record.inward_qty < 0 or record.outward_qty < 0 or record.unit_value < 0:
                raise ValidationError(_("Quantities and unit value must be zero or greater."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("product_id") and not vals.get("product_category_id"):
                product = self.env["product.product"].browse(vals["product_id"])
                vals["description"] = vals.get("description") or product.display_name
                vals["product_category_id"] = product.categ_id.id
                vals["hs_code"] = vals.get("hs_code") or product.hs_code or False
                vals["uom_id"] = vals.get("uom_id") or product.uom_id.id
        records = super().create(vals_list)
        records.mapped("audit_id")._sync_from_product_lines()
        return records

    def write(self, vals):
        if vals.get("product_id") and not vals.get("product_category_id"):
            product = self.env["product.product"].browse(vals["product_id"])
            vals.setdefault("description", product.display_name)
            vals.setdefault("product_category_id", product.categ_id.id)
            vals.setdefault("hs_code", product.hs_code or False)
            vals.setdefault("uom_id", product.uom_id.id)
        result = super().write(vals)
        self.mapped("audit_id")._sync_from_product_lines()
        return result

    def unlink(self):
        audits = self.mapped("audit_id")
        for record in self:
            if record.audit_id.state != "draft":
                raise UserError(_("You can only delete audit product lines while the audit log is in draft."))
        result = super().unlink()
        audits._sync_from_product_lines()
        return result


class CustomsAuditLogLine(models.Model):
    _name = "customs.audit.log.line"
    _description = "Customs Audit Log Line"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "date asc, id asc"
    _check_company_auto = True
    _rec_name = "description"

    audit_id = fields.Many2one(
        "customs.audit.log",
        string="Audit Log",
        required=True,
        ondelete="cascade",
        check_company=True,
        index=True,
    )
    company_id = fields.Many2one(related="audit_id.company_id", store=True, index=True)
    date = fields.Date(string="Date", default=fields.Date.context_today, required=True, tracking=True)
    description = fields.Char(string="Description", required=True, tracking=True)
    inward_qty = fields.Float(string="Inward Quantity", default=0.0, tracking=True)
    outward_qty = fields.Float(string="Outward Quantity", default=0.0, tracking=True)
    running_balance = fields.Float(
        string="Running Balance",
        compute="_compute_running_balance",
        store=True,
    )
    reference = fields.Char(string="Reference", tracking=True)
    @api.depends(
        "audit_id.audit_line_ids.date",
        "audit_id.audit_line_ids.inward_qty",
        "audit_id.audit_line_ids.outward_qty",
    )
    def _compute_running_balance(self):
        for audit in self.mapped("audit_id"):
            running = 0.0
            for line in audit.audit_line_ids.sorted(key=lambda item: (item.date or fields.Date.today(), item.id)):
                running += line.inward_qty - line.outward_qty
                line.running_balance = running
        for line in self.filtered(lambda record: not record.audit_id):
            line.running_balance = line.inward_qty - line.outward_qty

    @api.constrains("inward_qty", "outward_qty")
    def _check_quantities(self):
        for record in self:
            if record.inward_qty < 0 or record.outward_qty < 0:
                raise ValidationError(_("Line quantities must be zero or greater."))

    def unlink(self):
        for record in self:
            if record.audit_id.state != "draft":
                raise UserError(_("You can only delete line items while the audit log is in draft."))
        return super().unlink()
