from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import html_escape

from .logistics_constants import GATEPASS_TYPES, get_gatepass_movement_type


class LocalGatepassLog(models.Model):
    _name = "local.gatepass.log"
    _description = "Local Gatepass Log"
    _inherit = ["mail.thread", "mail.activity.mixin", "logistics.documents.mixin"]
    _order = "issue_date desc, id desc"
    _check_company_auto = True

    name = fields.Char(
        string="Gatepass Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
        index=True,
        tracking=True,
    )
    gatepass_type = fields.Selection(
        selection=GATEPASS_TYPES,
        string="Gatepass Type Legacy",
        required=False,
        tracking=True,
        index=True,
    )
    gatepass_type_id = fields.Many2one(
        "gatepass.type",
        string="Gatepass Type",
        required=True,
        tracking=True,
        index=True,
    )
    gatepass_number = fields.Char(
        string="Gatepass Number",
        required=True,
        index=True,
        tracking=True,
    )
    issue_date = fields.Date(
        string="Issue Date",
        default=fields.Date.context_today,
        required=True,
        tracking=True,
        index=True,
    )
    expiry_date = fields.Date(string="Expiry Date", tracking=True, index=True)
    product_ids = fields.Many2many(
        "product.product",
        string="Products",
        compute="_compute_products",
        store=True,
    )
    transporter_id = fields.Many2one("res.partner", string="Transporter", tracking=True)
    vehicle_number = fields.Char(string="Vehicle Number", tracking=True)
    driver_name = fields.Char(string="Driver Name", tracking=True)
    driver_license = fields.Char(string="Driver License", tracking=True)
    jafza_gate_number = fields.Char(string="JAFZA Gate Number", tracking=True)
    security_pass_number = fields.Char(string="Security Pass Number", tracking=True)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
        tracking=True,
        index=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("issued", "Issued"),
            ("in_transit", "In Transit"),
            ("completed", "Completed"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        required=True,
        tracking=True,
        copy=False,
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
    audit_log_id = fields.Many2one(
        "customs.audit.log",
        string="Customs Audit Log",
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
    sale_order_line_id = fields.Many2one(
        "sale.order.line",
        string="Sale Order Line",
        ondelete="set null",
        check_company=True,
    )
    purchase_order_line_id = fields.Many2one(
        "purchase.order.line",
        string="Purchase Order Line",
        ondelete="set null",
        check_company=True,
    )
    product_line_ids = fields.One2many(
        "local.gatepass.product.line",
        "gatepass_id",
        string="Product Lines",
    )
    gatepass_line_ids = fields.One2many("local.gatepass.line", "gatepass_id", string="Movement Lines")
    boe_id = fields.Many2one(
        "boe.log",
        string="BOE",
        ondelete="set null",
        check_company=True,
        tracking=True,
    )
    boe_count = fields.Integer(string="BOE Count", compute="_compute_boe_count")
    shipment_partner_id = fields.Many2one(
        "res.partner",
        string="Customer / Vendor",
        related="shipment_id.partner_id",
        readonly=True,
    )
    shipment_responsible_id = fields.Many2one(
        "res.partner",
        string="Responsible",
        related="shipment_id.responsible_id",
        readonly=True,
    )
    shipment_type = fields.Selection(
        string="Shipment Type",
        related="shipment_id.shipment_type",
        readonly=True,
    )
    shipment_incoterm_id = fields.Many2one(
        "account.incoterms",
        string="Shipment Incoterm",
        related="shipment_id.incoterm_id",
        readonly=True,
    )
    shipment_incoterm_location = fields.Char(
        string="Shipment Incoterm Location",
        related="shipment_id.incoterm_location",
        readonly=True,
    )
    shipment_etd = fields.Date(string="Shipment ETD", related="shipment_id.etd", readonly=True)
    shipment_eta = fields.Date(string="Shipment ETA", related="shipment_id.eta", readonly=True)
    shipment_container_number = fields.Char(
        string="Shipment Container Number",
        related="shipment_id.container_number",
        readonly=True,
    )
    shipment_vessel_name = fields.Char(
        string="Shipment Vessel Name",
        related="shipment_id.vessel_name",
        readonly=True,
    )
    shipment_flight_number = fields.Char(
        string="Shipment Flight Number",
        related="shipment_id.flight_number",
        readonly=True,
    )
    shipment_vehicle_number = fields.Char(
        string="Shipment Vehicle Number",
        related="shipment_id.vehicle_number",
        readonly=True,
    )
    shipment_driver_name = fields.Char(
        string="Shipment Driver Name",
        related="shipment_id.driver_name",
        readonly=True,
    )
    shipment_port_of_loading = fields.Char(
        string="Loading Place",
        related="shipment_id.port_of_loading",
        readonly=True,
    )
    shipment_port_of_loading_country_id = fields.Many2one(
        "res.country",
        string="Loading Place Country",
        related="shipment_id.port_of_loading_country_id",
        readonly=True,
    )
    shipment_port_of_discharge = fields.Char(
        string="Discharge Place",
        related="shipment_id.port_of_discharge",
        readonly=True,
    )
    shipment_port_of_discharge_country_id = fields.Many2one(
        "res.country",
        string="Discharge Place Country",
        related="shipment_id.port_of_discharge_country_id",
        readonly=True,
    )
    boe_type_id = fields.Many2one(
        "boe.type",
        string="BOE Type",
        related="boe_id.boe_type_id",
        readonly=True,
    )
    boe_direction = fields.Selection(
        string="BOE Direction",
        related="boe_id.boe_direction",
        readonly=True,
    )
    boe_number = fields.Char(string="BOE Number", related="boe_id.boe_number", readonly=True)
    boe_date = fields.Date(string="BOE Date", related="boe_id.boe_date", readonly=True)
    boe_customs_authority = fields.Char(
        string="Customs Authority",
        related="boe_id.customs_authority",
        readonly=True,
    )
    boe_customs_broker_id = fields.Many2one(
        "res.partner",
        string="Customs Broker",
        related="boe_id.customs_broker_id",
        readonly=True,
    )
    boe_incoterm_id = fields.Many2one(
        "account.incoterms",
        string="BOE Incoterm",
        related="boe_id.incoterm_id",
        readonly=True,
    )
    boe_incoterm_location = fields.Char(
        string="BOE Incoterm Location",
        related="boe_id.incoterm_location",
        readonly=True,
    )
    boe_shipment_type = fields.Selection(
        string="BOE Shipment Type",
        related="boe_id.shipment_type",
        readonly=True,
    )
    boe_port_of_entry = fields.Char(
        string="Port of Entry",
        related="boe_id.port_of_entry",
        readonly=True,
    )
    boe_port_of_exit = fields.Char(
        string="Port of Exit",
        related="boe_id.port_of_exit",
        readonly=True,
    )
    boe_vessel_name = fields.Char(
        string="BOE Vessel Name",
        related="boe_id.vessel_name",
        readonly=True,
    )
    boe_flight_number = fields.Char(
        string="BOE Flight Number",
        related="boe_id.flight_number",
        readonly=True,
    )
    boe_vehicle_number = fields.Char(
        string="BOE Vehicle Number",
        related="boe_id.vehicle_number",
        readonly=True,
    )
    boe_driver_name = fields.Char(
        string="BOE Driver Name",
        related="boe_id.driver_name",
        readonly=True,
    )
    boe_bl_number = fields.Char(
        string="Bill of Lading Number",
        related="boe_id.bl_number",
        readonly=True,
    )
    boe_container_numbers = fields.Text(
        string="BOE Container Numbers",
        related="boe_id.container_numbers",
        readonly=True,
    )
    movement_timeline_html = fields.Html(
        string="Movement Timeline",
        compute="_compute_movement_timeline_html",
        sanitize=True,
    )
    remarks = fields.Text(string="Remarks")

    _number_company_uniq = models.Constraint(
        "unique(gatepass_number, company_id)",
        "The gatepass number must be unique per company.",
    )

    @api.depends(
        "product_line_ids.product_id",
        "product_line_ids.product_id.display_name",
    )
    def _compute_products(self):
        for record in self:
            products = record.product_line_ids.mapped("product_id")
            record.product_ids = products

    @api.depends("boe_id")
    def _compute_boe_count(self):
        for record in self:
            record.boe_count = 1 if record.boe_id else 0

    @api.depends(
        "gatepass_line_ids.movement_date",
        "gatepass_line_ids.movement_type",
        "gatepass_line_ids.quantity",
        "gatepass_line_ids.product_id",
        "gatepass_line_ids.product_id.display_name",
        "gatepass_line_ids.reference",
        "gatepass_line_ids.running_balance",
    )
    def _compute_movement_timeline_html(self):
        for record in self:
            if not record.gatepass_line_ids:
                record.movement_timeline_html = _(
                    "<div class='text-muted'>No movement history has been recorded yet.</div>"
                )
                continue
            items = []
            for line in record.gatepass_line_ids.sorted(
                key=lambda item: (item.movement_date or fields.Date.today(), item.id)
            ):
                label = _("Inward") if line.movement_type == "inward" else _("Outward")
                product_text = (
                    " | %s: %s"
                    % (html_escape(_("Product")), html_escape(line.product_id.display_name))
                    if line.product_id
                    else ""
                )
                items.append(
                    "<li><strong>%s</strong> - %s: <strong>%s</strong>%s | %s: <strong>%s</strong>%s</li>"
                    % (
                        html_escape(fields.Date.to_string(line.movement_date) or ""),
                        html_escape(label),
                        html_escape(str(line.quantity)),
                        product_text,
                        html_escape(_("Running Balance")),
                        html_escape(str(line.running_balance)),
                        (
                            " | %s: %s"
                            % (html_escape(_("Reference")), html_escape(line.reference))
                            if line.reference
                            else ""
                        ),
                    )
                )
            record.movement_timeline_html = "<ul class='mb-0'>%s</ul>" % "".join(items)

    @api.onchange("product_line_ids")
    def _onchange_product_line_ids(self):
        self._sync_from_product_lines()

    def _get_gatepass_type_record(self):
        self.ensure_one()
        gatepass_type_model = self.env["gatepass.type"].sudo()
        if self.gatepass_type_id:
            return self.gatepass_type_id.sudo()
        if self.gatepass_type:
            return gatepass_type_model._get_type_from_legacy_value(self.gatepass_type)
        return gatepass_type_model._get_default_type("outward")

    @api.constrains("product_line_ids")
    def _check_products(self):
        for record in self:
            if not record.product_line_ids:
                raise ValidationError(_("Add at least one product line on the gatepass."))

    @api.constrains("issue_date", "expiry_date")
    def _check_dates(self):
        for record in self:
            if record.issue_date and record.expiry_date and record.expiry_date < record.issue_date:
                raise ValidationError(_("The expiry date cannot be earlier than the issue date."))

    @api.model_create_multi
    def create(self, vals_list):
        sequence = self.env["ir.sequence"]
        gatepass_type_model = self.env["gatepass.type"].sudo()
        AuditLog = self.env["customs.audit.log"]
        for vals in vals_list:
            if vals.get("name", _("New")) == _("New"):
                vals["name"] = sequence.next_by_code("local.gatepass.log") or _("New")
            if not vals.get("gatepass_type_id"):
                legacy_gatepass_type = vals.get("gatepass_type")
                if legacy_gatepass_type:
                    vals["gatepass_type_id"] = gatepass_type_model._get_type_from_legacy_value(legacy_gatepass_type).id
                else:
                    vals["gatepass_type_id"] = gatepass_type_model._get_default_type("outward").id
            if vals.get("audit_log_id") and "boe_id" not in vals:
                vals["boe_id"] = AuditLog.browse(vals["audit_log_id"]).source_boe_id.id
        records = super().create(vals_list)
        records._sync_from_product_lines()
        return records

    def write(self, vals):
        vals = dict(vals)
        if vals.get("gatepass_type") and not vals.get("gatepass_type_id"):
            vals["gatepass_type_id"] = self.env["gatepass.type"].sudo()._get_type_from_legacy_value(vals["gatepass_type"]).id
        if "audit_log_id" in vals and "boe_id" not in vals:
            audit_log = self.env["customs.audit.log"].browse(vals["audit_log_id"])
            vals["boe_id"] = audit_log.source_boe_id.id if audit_log else False
        result = super().write(vals)
        if not self.env.context.get("skip_product_line_sync"):
            self._sync_from_product_lines()
        return result

    def init(self):
        cr = self.env.cr
        gatepass_type_model = self.env["gatepass.type"].sudo()
        gatepass_type_model._ensure_default_types()
        outward_type = gatepass_type_model._get_default_type("outward")
        inward_type = gatepass_type_model._get_default_type("inward")
        if outward_type:
            cr.execute(
                """
                UPDATE local_gatepass_log
                   SET gatepass_type_id = %s
                 WHERE gatepass_type_id IS NULL
                   AND gatepass_type = %s
                """,
                [outward_type.id, "jafza_to_mainland"],
            )
        if inward_type:
            cr.execute(
                """
                UPDATE local_gatepass_log
                   SET gatepass_type_id = %s
                 WHERE gatepass_type_id IS NULL
                   AND gatepass_type = %s
                """,
                [inward_type.id, "mainland_to_jafza"],
            )
        cr.execute(
            """
            UPDATE local_gatepass_log AS gatepass
               SET boe_id = audit.source_boe_id
              FROM customs_audit_log AS audit
             WHERE gatepass.boe_id IS NULL
               AND gatepass.audit_log_id = audit.id
               AND audit.source_boe_id IS NOT NULL
            """
        )

    def unlink(self):
        for record in self:
            if record.state not in ("draft", "cancelled"):
                raise UserError(_("Only draft or cancelled gatepasses can be deleted."))
        return super().unlink()

    def _sync_from_product_lines(self):
        if self.env.context.get("skip_product_line_sync"):
            return
        many2one_fields = {
            "sale_order_line_id": "sale.order.line",
            "purchase_order_line_id": "purchase.order.line",
        }
        for record in self:
            update_vals = {
                "sale_order_line_id": False,
                "purchase_order_line_id": False,
            }
            if record.product_line_ids:
                first_line = record.product_line_ids[0]
            else:
                first_line = False
            if len(record.product_line_ids) == 1:
                update_vals.update(
                    {
                        "sale_order_line_id": first_line.sale_order_line_id.id,
                        "purchase_order_line_id": first_line.purchase_order_line_id.id,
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

    def _get_running_balance_start(self, actual_qty):
        self.ensure_one()
        return 0.0 if get_gatepass_movement_type(self.gatepass_type_id or self.gatepass_type) == "inward" else actual_qty

    def action_issue(self):
        for record in self:
            if record.state != "draft":
                raise UserError(_("Only draft gatepasses can be issued."))
            record.state = "issued"

    def action_start_transit(self):
        for record in self:
            if record.state not in ("issued", "draft"):
                raise UserError(_("Only draft or issued gatepasses can be moved to transit."))
            record.state = "in_transit"

    def action_complete(self):
        for record in self:
            if record.state not in ("issued", "in_transit"):
                raise UserError(_("Only issued or in-transit gatepasses can be completed."))
            record.state = "completed"

    def action_cancel(self):
        self.state = "cancelled"

    def action_reset_to_draft(self):
        self.state = "draft"

    def action_print_report(self):
        return self.env.ref("customs_logistics_manager.action_report_local_gatepass").report_action(self)

    def action_open_shipment(self):
        self.ensure_one()
        if not self.shipment_id:
            raise UserError(_("No shipment is linked to this gatepass yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Shipment"),
            "res_model": "shipment.portal.record",
            "view_mode": "form",
            "res_id": self.shipment_id.id,
        }

    def action_open_boes(self):
        self.ensure_one()
        if not self.boe_id:
            raise UserError(_("No BOE is linked to this gatepass yet."))
        return self.env["boe.log"]._get_boe_window_action(self.boe_id, direction=self.boe_id.boe_direction)

    def action_open_audit_log(self):
        self.ensure_one()
        if not self.audit_log_id:
            raise UserError(_("No customs audit log is linked to this gatepass yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Customs Audit Log"),
            "res_model": "customs.audit.log",
            "view_mode": "form",
            "res_id": self.audit_log_id.id,
        }

    def action_open_sale_order(self):
        self.ensure_one()
        if not self.sale_order_id:
            raise UserError(_("No sale order is linked to this gatepass yet."))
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
            raise UserError(_("No purchase order is linked to this gatepass yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Purchase Order"),
            "res_model": "purchase.order",
            "view_mode": "form",
            "res_id": self.purchase_order_id.id,
        }

    def _get_logistics_document_schema_xmlid(self):
        return "customs_logistics_manager.documents_folder_gatepass"

    def _get_document_partner(self):
        self.ensure_one()
        return self.shipment_partner_id


class LocalGatepassLine(models.Model):
    _name = "local.gatepass.line"
    _description = "Local Gatepass Movement Line"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "movement_date asc, id asc"
    _check_company_auto = True

    gatepass_id = fields.Many2one(
        "local.gatepass.log",
        string="Gatepass",
        required=True,
        ondelete="cascade",
        check_company=True,
        index=True,
    )
    company_id = fields.Many2one(related="gatepass_id.company_id", store=True, index=True)
    product_line_id = fields.Many2one(
        "local.gatepass.product.line",
        string="Product Line",
        ondelete="cascade",
        check_company=True,
        index=True,
    )
    product_id = fields.Many2one(
        "product.product",
        related="product_line_id.product_id",
        string="Product",
        store=True,
        index=True,
    )
    uom_id = fields.Many2one(
        "uom.uom",
        related="product_line_id.uom_id",
        string="Unit of Measure",
        store=True,
    )
    movement_date = fields.Date(
        string="Movement Date",
        required=True,
        default=fields.Date.context_today,
        tracking=True,
    )
    movement_type = fields.Selection(
        [("inward", "Inward"), ("outward", "Outward")],
        string="Movement Type",
        required=True,
        tracking=True,
    )
    quantity = fields.Float(string="Quantity", required=True, tracking=True)
    running_balance = fields.Float(
        string="Running Balance",
        compute="_compute_running_balance",
        store=True,
    )
    reference = fields.Char(string="Reference", tracking=True)
    verified_by = fields.Many2one(
        "res.users",
        string="Verified By",
        default=lambda self: self.env.user,
        tracking=True,
    )
    @api.depends(
        "gatepass_id.gatepass_type_id",
        "gatepass_id.gatepass_type",
        "gatepass_id.product_line_ids.actual_inward_qty",
        "gatepass_id.gatepass_line_ids.movement_date",
        "gatepass_id.gatepass_line_ids.movement_type",
        "gatepass_id.gatepass_line_ids.quantity",
        "gatepass_id.gatepass_line_ids.product_line_id",
        "product_line_id.actual_inward_qty",
        "product_line_id.gatepass_id.gatepass_type_id",
        "product_line_id.gatepass_id.gatepass_type",
        "product_line_id.movement_line_ids.movement_date",
        "product_line_id.movement_line_ids.movement_type",
        "product_line_id.movement_line_ids.quantity",
    )
    def _compute_running_balance(self):
        assigned_lines = self.filtered("product_line_id")
        for product_line in assigned_lines.mapped("product_line_id"):
            running = product_line.gatepass_id._get_running_balance_start(product_line.actual_inward_qty)
            for line in product_line.movement_line_ids.sorted(
                key=lambda item: (item.movement_date or fields.Date.today(), item.id)
            ):
                running += line.quantity if line.movement_type == "inward" else -line.quantity
                line.running_balance = running
        unassigned_lines = self.filtered(lambda record: record.gatepass_id and not record.product_line_id)
        for gatepass in unassigned_lines.mapped("gatepass_id"):
            running = gatepass._get_running_balance_start(sum(gatepass.product_line_ids.mapped("actual_inward_qty")))
            for line in gatepass.gatepass_line_ids.filtered(lambda item: not item.product_line_id).sorted(
                key=lambda item: (item.movement_date or fields.Date.today(), item.id)
            ):
                running += line.quantity if line.movement_type == "inward" else -line.quantity
                line.running_balance = running
        for line in self.filtered(lambda record: not record.gatepass_id):
            line.running_balance = line.quantity if line.movement_type == "inward" else -line.quantity

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            gatepass = self.env["local.gatepass.log"].browse(vals.get("gatepass_id"))
            if gatepass and gatepass.product_line_ids and not vals.get("product_line_id"):
                if len(gatepass.product_line_ids) == 1:
                    vals["product_line_id"] = gatepass.product_line_ids.id
        return super().create(vals_list)

    @api.constrains("gatepass_id", "product_line_id")
    def _check_product_line_assignment(self):
        for record in self:
            if not record.gatepass_id or not record.gatepass_id.product_line_ids:
                continue
            if record.product_line_id and record.product_line_id.gatepass_id != record.gatepass_id:
                raise ValidationError(_("The selected product line must belong to the same gatepass."))
            if len(record.gatepass_id.product_line_ids) > 1 and not record.product_line_id:
                raise ValidationError(
                    _("Select a product line for every movement entry on a multi-product gatepass.")
                )

    @api.constrains("quantity")
    def _check_quantity(self):
        for record in self:
            if record.quantity <= 0:
                raise ValidationError(_("Movement quantities must be greater than zero."))

    def unlink(self):
        for record in self:
            if record.gatepass_id.state not in ("draft", "issued", "in_transit"):
                raise UserError(_("You can only delete movement lines before the gatepass is completed."))
        return super().unlink()


class LocalGatepassProductLine(models.Model):
    _name = "local.gatepass.product.line"
    _description = "Local Gatepass Product Line"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id asc"
    _check_company_auto = True
    _rec_name = "product_id"

    gatepass_id = fields.Many2one(
        "local.gatepass.log",
        string="Gatepass",
        required=True,
        ondelete="cascade",
        check_company=True,
        index=True,
    )
    company_id = fields.Many2one(related="gatepass_id.company_id", store=True, index=True)
    product_id = fields.Many2one("product.product", string="Product", required=True, tracking=True)
    description = fields.Char(
        string="Description",
        compute="_compute_product_display_fields",
        store=True,
    )
    hs_code = fields.Char(
        string="HS Code",
        compute="_compute_product_display_fields",
        store=True,
    )
    uom_id = fields.Many2one("uom.uom", string="Unit of Measure", tracking=True)
    estimated_inward_qty = fields.Float(string="Estimated Inward Quantity", tracking=True)
    actual_inward_qty = fields.Float(string="Actual Inward Quantity", tracking=True)
    outward_qty = fields.Float(
        string="Outward Quantity",
        compute="_compute_quantity_metrics",
        store=True,
    )
    balance_qty = fields.Float(
        string="Balance Quantity",
        compute="_compute_quantity_metrics",
        store=True,
    )
    variance_qty = fields.Float(
        string="Variance Quantity",
        compute="_compute_quantity_metrics",
        store=True,
    )
    variance_exists = fields.Boolean(
        string="Has Variance",
        compute="_compute_quantity_metrics",
        store=True,
    )
    sale_order_line_id = fields.Many2one(
        "sale.order.line",
        string="Sale Order Line",
        ondelete="set null",
        check_company=True,
    )
    purchase_order_line_id = fields.Many2one(
        "purchase.order.line",
        string="Purchase Order Line",
        ondelete="set null",
        check_company=True,
    )
    movement_line_ids = fields.One2many(
        "local.gatepass.line",
        "product_line_id",
        string="Movement Lines",
    )

    @api.depends(
        "product_id",
        "product_id.display_name",
        "sale_order_line_id.name",
        "purchase_order_line_id.name",
    )
    def _compute_product_display_fields(self):
        for record in self:
            if record.sale_order_line_id and record.sale_order_line_id.name:
                record.description = record.sale_order_line_id.name
            elif record.purchase_order_line_id and record.purchase_order_line_id.name:
                record.description = record.purchase_order_line_id.name
            else:
                record.description = record.product_id.display_name if record.product_id else False
            product = record.product_id
            if product and "hs_code" in product._fields:
                record.hs_code = product.hs_code or False
            elif product and "hs_code" in product.product_tmpl_id._fields:
                record.hs_code = product.product_tmpl_id.hs_code or False
            else:
                record.hs_code = False

    @api.depends("actual_inward_qty", "estimated_inward_qty", "movement_line_ids.quantity", "movement_line_ids.movement_type")
    def _compute_quantity_metrics(self):
        for record in self:
            outward_qty = sum(
                line.quantity for line in record.movement_line_ids if line.movement_type == "outward"
            )
            record.outward_qty = outward_qty
            record.balance_qty = record.actual_inward_qty - outward_qty
            record.variance_qty = record.estimated_inward_qty - record.actual_inward_qty
            record.variance_exists = abs(record.variance_qty) > 0.0001

    @api.onchange("product_id")
    def _onchange_product_id(self):
        for record in self:
            if record.product_id:
                record.uom_id = record.product_id.uom_id

    @api.constrains("estimated_inward_qty", "actual_inward_qty")
    def _check_positive_quantities(self):
        for record in self:
            if record.estimated_inward_qty < 0 or record.actual_inward_qty < 0:
                raise ValidationError(_("Estimated and actual inward quantities must be zero or greater."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("product_id") and not vals.get("uom_id"):
                vals["uom_id"] = self.env["product.product"].browse(vals["product_id"]).uom_id.id
        records = super().create(vals_list)
        records.mapped("gatepass_id")._sync_from_product_lines()
        return records

    def write(self, vals):
        if vals.get("product_id") and not vals.get("uom_id"):
            vals["uom_id"] = self.env["product.product"].browse(vals["product_id"]).uom_id.id
        result = super().write(vals)
        self.mapped("gatepass_id")._sync_from_product_lines()
        return result

    def unlink(self):
        gatepasses = self.mapped("gatepass_id")
        for record in self:
            if record.gatepass_id.state not in ("draft", "issued", "in_transit"):
                raise UserError(_("You can only delete product lines before the gatepass is completed."))
        result = super().unlink()
        gatepasses._sync_from_product_lines()
        return result
