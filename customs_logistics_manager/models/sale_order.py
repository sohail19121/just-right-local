from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .logistics_constants import (
    SHIPMENT_TYPES,
    get_boe_quantity_values,
    get_gatepass_movement_type,
    get_movement_quantity_values,
)


class SaleOrder(models.Model):
    _inherit = "sale.order"

    logistics_shipment_id = fields.Many2one(
        "shipment.portal.record",
        string="Logistics Shipment",
        copy=False,
    )
    logistics_audit_log_ids = fields.One2many(
        "customs.audit.log",
        "source_sale_order_id",
        string="Customs Audit Logs",
    )
    logistics_boe_ids = fields.One2many(
        "boe.log",
        "sale_order_id",
        string="BOE Logs",
    )
    logistics_gatepass_ids = fields.One2many(
        "local.gatepass.log",
        "sale_order_id",
        string="Gatepasses",
    )
    logistics_shipment_count = fields.Integer(
        string="Shipment Count",
        compute="_compute_logistics_counts",
    )
    logistics_audit_count = fields.Integer(
        string="Audit Count",
        compute="_compute_logistics_counts",
    )
    logistics_boe_count = fields.Integer(
        string="BOE Count",
        compute="_compute_logistics_counts",
    )
    logistics_gatepass_count = fields.Integer(
        string="Gatepass Count",
        compute="_compute_logistics_counts",
    )
    logistics_shipment_type = fields.Selection(
        selection=SHIPMENT_TYPES,
        string="Shipment Type",
        default="export_sea",
    )
    logistics_container_number = fields.Char(string="Container Number")
    logistics_vessel_name = fields.Char(string="Vessel Name")
    logistics_flight_number = fields.Char(string="Flight Number")
    logistics_vehicle_number = fields.Char(string="Vehicle Number")
    logistics_driver_name = fields.Char(string="Driver Name")
    logistics_etd = fields.Date(string="ETD")
    logistics_eta = fields.Date(string="ETA")
    logistics_port_of_loading = fields.Char(string="Loading Place")
    logistics_port_of_loading_country_id = fields.Many2one("res.country", string="Loading Place Country")
    logistics_port_of_discharge = fields.Char(string="Discharge Place")
    logistics_port_of_discharge_country_id = fields.Many2one("res.country", string="Discharge Place Country")
    logistics_internal_notes = fields.Text(string="Logistics Internal Notes")

    @api.depends(
        "logistics_shipment_id",
        "logistics_audit_log_ids",
        "logistics_boe_ids",
        "logistics_gatepass_ids",
    )
    def _compute_logistics_counts(self):
        Shipment = self.env["shipment.portal.record"]
        for order in self:
            order.logistics_shipment_count = Shipment.search_count([("sale_order_id", "=", order.id)])
            order.logistics_audit_count = len(order.logistics_audit_log_ids)
            order.logistics_boe_count = len(order.logistics_boe_ids)
            order.logistics_gatepass_count = len(order.logistics_gatepass_ids)

    def write(self, vals):
        result = super().write(vals)
        if {
            "partner_id",
            "company_id",
            "currency_id",
            "payment_term_id",
            "incoterm",
            "incoterm_location",
            "commitment_date",
            "expected_date",
            "order_line",
            "logistics_shipment_type",
            "logistics_container_number",
            "logistics_vessel_name",
            "logistics_flight_number",
            "logistics_vehicle_number",
            "logistics_driver_name",
            "logistics_etd",
            "logistics_eta",
            "logistics_port_of_loading",
            "logistics_port_of_loading_country_id",
            "logistics_port_of_discharge",
            "logistics_port_of_discharge_country_id",
            "logistics_internal_notes",
        } & set(vals):
            self._sync_logistics_shipment()
        return result

    def action_confirm(self):
        return super().action_confirm()

    def _get_sale_product_lines(self):
        return self.order_line.filtered(lambda line: not line.display_type and line.product_id)

    def _get_sale_done_delivery_pickings(self):
        self.ensure_one()
        return self.picking_ids.filtered(lambda picking: picking.state == "done" and picking.picking_type_code == "outgoing")

    def _get_sale_logistics_qty_by_line_id(self):
        self.ensure_one()
        sale_lines = self._get_sale_product_lines()
        done_pickings = self._get_sale_done_delivery_pickings()
        if not done_pickings:
            return {line.id: line.product_uom_qty for line in sale_lines}
        quantity_by_line = {line.id: 0.0 for line in sale_lines}
        done_moves = done_pickings.move_ids.filtered(
            lambda move: move.state == "done" and move.sale_line_id and move.sale_line_id.id in quantity_by_line and move.quantity
        )
        for move in done_moves:
            sale_line = move.sale_line_id
            quantity_by_line[sale_line.id] += move.product_uom._compute_quantity(
                move.quantity,
                sale_line.product_uom_id,
                rounding_method="HALF-UP",
            )
        return {
            line_id: quantity
            for line_id, quantity in quantity_by_line.items()
            if quantity > 0
        }

    def _get_sale_logistics_lines_with_qty(self):
        self.ensure_one()
        quantity_by_line = self._get_sale_logistics_qty_by_line_id()
        return [
            (line, quantity_by_line[line.id])
            for line in self._get_sale_product_lines()
            if quantity_by_line.get(line.id)
        ]

    def _prepare_sale_shipment_vals(self):
        self.ensure_one()
        company = self.company_id
        shipment_date = self.logistics_etd or self.commitment_date or self.expected_date or fields.Date.context_today(self)
        invoice_moves = self.invoice_ids.filtered(
            lambda move: move.move_type in ("out_invoice", "out_refund") and move.state != "cancel"
        )
        vals = {
            "partner_id": self.partner_id.id,
            "shipment_type": self.logistics_shipment_type or company.sale_shipment_type,
            "sale_order_id": self.id,
            "company_id": company.id,
            "currency_id": self.currency_id.id,
            "payment_term_id": self.payment_term_id.id,
            "incoterm_id": self.incoterm.id,
            "incoterm_location": self.incoterm_location,
            "container_number": self.logistics_container_number,
            "vessel_name": self.logistics_vessel_name,
            "flight_number": self.logistics_flight_number,
            "vehicle_number": self.logistics_vehicle_number,
            "driver_name": self.logistics_driver_name,
            "etd": shipment_date,
            "eta": self.logistics_eta or shipment_date,
            "port_of_loading": self.logistics_port_of_loading,
            "port_of_loading_country_id": self.logistics_port_of_loading_country_id.id,
            "port_of_discharge": self.logistics_port_of_discharge,
            "port_of_discharge_country_id": self.logistics_port_of_discharge_country_id.id,
            "internal_notes": self.logistics_internal_notes or _("Auto-created from Sale Order %s.") % self.name,
        }
        if invoice_moves:
            vals["invoice_ids"] = [(6, 0, invoice_moves.ids)]
        return vals

    def _prepare_sale_boe_logistics_vals(self):
        self.ensure_one()
        shipment = self.logistics_shipment_id
        shipment_type = shipment.shipment_type if shipment else self.logistics_shipment_type
        is_sea = shipment_type in ("export_sea", "import_sea")
        is_air = shipment_type in ("export_air", "import_air")
        is_land = shipment_type in ("export_land", "import_land")
        return {
            "shipment_type": shipment_type or False,
            "port_of_entry": (shipment.port_of_discharge if shipment else self.logistics_port_of_discharge) or False,
            "port_of_exit": (shipment.port_of_loading if shipment else self.logistics_port_of_loading) or False,
            "vessel_name": (shipment.vessel_name if shipment else self.logistics_vessel_name) if is_sea else False,
            "flight_number": (shipment.flight_number if shipment else self.logistics_flight_number) if is_air else False,
            "vehicle_number": (shipment.vehicle_number if shipment else self.logistics_vehicle_number) if is_land else False,
            "driver_name": (shipment.driver_name if shipment else self.logistics_driver_name) if is_land else False,
            "container_numbers": (
                (shipment.container_number if shipment else self.logistics_container_number) if is_sea else False
            ),
        }

    def _sync_logistics_shipment(self, allow_create=False):
        Shipment = self.env["shipment.portal.record"]
        for order in self:
            company = order.company_id
            if not company.sale_auto_create_shipment or not order.partner_id or order.state == "cancel":
                continue
            shipment_vals = order._prepare_sale_shipment_vals()
            if order.logistics_shipment_id:
                if order.logistics_shipment_id.state == "draft":
                    order.logistics_shipment_id.write(shipment_vals)
                    order.logistics_shipment_id._sync_product_lines_from_source()
                continue
            if not allow_create:
                continue
            if order.state not in ("sale", "done"):
                continue
            order.logistics_shipment_id = Shipment.create(shipment_vals)

    def _prepare_sale_audit_vals(self):
        self.ensure_one()
        company = self.company_id
        line_quantities = self._get_sale_logistics_lines_with_qty()
        movement_type = self.env["audit.movement.type"].sudo()._get_sale_trigger_type()
        product_lines = []
        audit_lines = []
        total_declared_value = 0.0
        for line, quantity in line_quantities:
            qty_vals = get_movement_quantity_values(movement_type, quantity)
            total_declared_value += (
                line.price_subtotal * (quantity / line.product_uom_qty)
                if line.product_uom_qty
                else 0.0
            )
            product_lines.append(
                (
                    0,
                    0,
                    {
                        "product_id": line.product_id.id,
                        "product_category_id": line.product_id.categ_id.id,
                        "hs_code": line.product_id.hs_code or False,
                        "inward_qty": qty_vals["inward_qty"],
                        "outward_qty": qty_vals["outward_qty"],
                        "unit_value": line.price_unit,
                        "uom_id": line.product_uom_id.id,
                    },
                )
            )
            audit_lines.append(
                (
                    0,
                    0,
                    {
                        "date": self.date_order.date() if self.date_order else fields.Date.context_today(self),
                        "description": line.product_id.display_name,
                        "inward_qty": qty_vals["inward_qty"],
                        "outward_qty": qty_vals["outward_qty"],
                        "reference": self.name,
                    },
                )
            )
        first_line = line_quantities[0][0] if len(line_quantities) == 1 else False
        invoice_moves = self.invoice_ids.filtered(
            lambda move: move.move_type in ("out_invoice", "out_refund") and move.state != "cancel"
        )
        vals = {
            "movement_type_id": movement_type.id,
            "movement_type": movement_type.legacy_code or movement_type.name,
            "product_id": first_line.product_id.id if first_line else False,
            "product_category_id": first_line.product_id.categ_id.id if first_line else False,
            "uom_id": first_line.product_uom_id.id if first_line else False,
            "date": self.date_order.date() if self.date_order else fields.Date.context_today(self),
            "reference_number": self.name,
            "partner_id": self.partner_id.id,
            "company_id": company.id,
            "currency_id": self.currency_id.id,
            "declared_value": total_declared_value,
            "remarks": _("Auto-created from Sale Order %s.") % self.name,
            "shipment_id": self.logistics_shipment_id.id,
            "source_sale_order_id": self.id,
            "product_line_ids": product_lines,
            "audit_line_ids": audit_lines,
        }
        if len(invoice_moves) == 1:
            vals["source_invoice_id"] = invoice_moves.id
        return vals

    def _ensure_sale_audit_log(self):
        Audit = self.env["customs.audit.log"]
        for order in self:
            company = order.company_id
            if not company.sale_auto_create_audit_log or not order._get_sale_logistics_lines_with_qty():
                continue
            if order.logistics_audit_log_ids:
                if order.logistics_shipment_id:
                    order.logistics_audit_log_ids.filtered(lambda audit: not audit.shipment_id).write(
                        {"shipment_id": order.logistics_shipment_id.id}
                    )
                draft_audits = order.logistics_audit_log_ids.filtered(lambda audit: audit.state == "draft")
                for audit in draft_audits:
                    audit_vals = order._prepare_sale_audit_vals()
                    product_line_commands = audit_vals.pop("product_line_ids")
                    audit_line_commands = audit_vals.pop("audit_line_ids")
                    audit.product_line_ids.unlink()
                    audit.audit_line_ids.unlink()
                    audit.write(audit_vals)
                    audit.write(
                        {
                            "product_line_ids": product_line_commands,
                            "audit_line_ids": audit_line_commands,
                        }
                    )
                    audit.write(audit_vals)
                continue
            Audit.create(order._prepare_sale_audit_vals())

    def _prepare_sale_boe_vals(self):
        self.ensure_one()
        company = self.company_id
        boe_type = company._get_sale_boe_type_record()
        sequence = self.env["ir.sequence"]
        invoice_moves = self.invoice_ids.filtered(
            lambda move: move.move_type in ("out_invoice", "out_refund") and move.state != "cancel"
        )
        vals = {
            "boe_type_id": boe_type.id,
            "boe_type": boe_type.legacy_code or boe_type.name,
            "boe_number": sequence.next_by_code("boe.log") or self.name,
            "boe_date": self.date_order.date() if self.date_order else fields.Date.context_today(self),
            "customs_authority": _("Auto from Sale Order"),
            "company_id": company.id,
            "currency_id": self.currency_id.id,
            "incoterm_id": self.incoterm.id,
            "incoterm_location": self.incoterm_location,
            "shipment_id": self.logistics_shipment_id.id,
            "sale_order_id": self.id,
            "related_audit_log_ids": [(6, 0, self.logistics_audit_log_ids.ids)],
            "product_ids": self._prepare_sale_boe_line_commands(boe_type),
            "remarks": _("Auto-created from Sale Order %s.") % self.name,
            **self._prepare_sale_boe_logistics_vals(),
        }
        if len(invoice_moves) == 1:
            vals["invoice_id"] = invoice_moves.id
        return vals

    def _prepare_sale_boe_line_commands(self, boe_type):
        self.ensure_one()
        boe_lines = []
        for line, quantity in self._get_sale_logistics_lines_with_qty():
            qty_vals = get_boe_quantity_values(boe_type, quantity)
            boe_lines.append(
                (
                    0,
                    0,
                    {
                        "product_id": line.product_id.id,
                        "hs_code": line.product_id.hs_code or False,
                        "inward_qty": qty_vals["inward_qty"],
                        "outward_qty": qty_vals["outward_qty"],
                        "unit_value": line.price_unit,
                        "uom_id": line.product_uom_id.id,
                    },
                )
            )
        return boe_lines

    def _ensure_sale_boe(self):
        Boe = self.env["boe.log"]
        for order in self:
            company = order.company_id
            if not company.sale_auto_create_boe or not order._get_sale_logistics_lines_with_qty():
                continue
            if order.logistics_boe_ids:
                updates = {}
                if order.logistics_shipment_id and not order.logistics_boe_ids.shipment_id:
                    updates["shipment_id"] = order.logistics_shipment_id.id
                if order.logistics_audit_log_ids:
                    updates["related_audit_log_ids"] = [
                        (6, 0, (order.logistics_boe_ids.related_audit_log_ids | order.logistics_audit_log_ids).ids)
                    ]
                if updates:
                    order.logistics_boe_ids.write(updates)
                draft_boes = order.logistics_boe_ids.filtered(lambda boe: boe.state == "draft")
                if draft_boes:
                    boe_product_lines = order._prepare_sale_boe_line_commands(company._get_sale_boe_type_record())
                    draft_boes.write(
                        {
                            "incoterm_id": order.incoterm.id,
                            "incoterm_location": order.incoterm_location,
                            "currency_id": order.currency_id.id,
                            "product_ids": [(5, 0, 0)] + boe_product_lines,
                            **order._prepare_sale_boe_logistics_vals(),
                        }
                    )
                if len(order.logistics_audit_log_ids) == 1 and not order.logistics_audit_log_ids.source_boe_id:
                    order.logistics_audit_log_ids.write({"source_boe_id": order.logistics_boe_ids[:1].id})
                continue
            boe = Boe.create(order._prepare_sale_boe_vals())
            if len(order.logistics_audit_log_ids) == 1 and not order.logistics_audit_log_ids.source_boe_id:
                order.logistics_audit_log_ids.write({"source_boe_id": boe.id})

    def _prepare_sale_gatepass_product_line_vals(self, line, quantity):
        self.ensure_one()
        return {
            "product_id": line.product_id.id,
            "uom_id": line.product_uom_id.id,
            "estimated_inward_qty": quantity,
            "actual_inward_qty": quantity,
            "sale_order_line_id": line.id,
        }

    def _prepare_sale_gatepass_vals(self, audit_log, boe=False):
        self.ensure_one()
        company = self.company_id
        line_quantities = self._get_sale_logistics_lines_with_qty()
        gatepass_type = company._get_sale_gatepass_type_record()
        sequence = self.env["ir.sequence"]
        return {
            "gatepass_type_id": gatepass_type.id,
            "gatepass_number": sequence.next_by_code("local.gatepass.log") or self.name,
            "issue_date": self.date_order.date() if self.date_order else fields.Date.context_today(self),
            "expiry_date": self.commitment_date or self.expected_date or fields.Date.context_today(self),
            "company_id": company.id,
            "shipment_id": self.logistics_shipment_id.id,
            "audit_log_id": audit_log.id if audit_log else False,
            "boe_id": boe.id if boe else False,
            "sale_order_id": self.id,
            "remarks": _("Auto-created from Sale Order %s.") % self.name,
            "product_line_ids": [
                (0, 0, self._prepare_sale_gatepass_product_line_vals(line, quantity))
                for line, quantity in line_quantities
            ],
        }

    def _sync_sale_gatepass_product_lines(self, gatepass):
        self.ensure_one()
        ProductLine = self.env["local.gatepass.product.line"]
        line_quantities = self._get_sale_logistics_lines_with_qty()
        existing_by_order_line = {
            product_line.sale_order_line_id.id: product_line
            for product_line in gatepass.product_line_ids.filtered("sale_order_line_id")
        }
        line_ids = {line.id for line, _quantity in line_quantities}
        for line, quantity in line_quantities:
            vals = self._prepare_sale_gatepass_product_line_vals(line, quantity)
            product_line = existing_by_order_line.get(line.id)
            if product_line:
                product_line.write(vals)
            else:
                product_line = ProductLine.create(dict(vals, gatepass_id=gatepass.id))
        stale_lines = gatepass.product_line_ids.filtered(
            lambda product_line: product_line.sale_order_line_id
            and product_line.sale_order_line_id.id not in line_ids
            and not product_line.movement_line_ids
        )
        if stale_lines:
            stale_lines.unlink()
        gatepass._sync_from_product_lines()

    def _sync_sale_gatepass_movements(self, gatepass):
        self.ensure_one()
        movement_type = get_gatepass_movement_type(gatepass.sudo().gatepass_type_id or gatepass.gatepass_type)
        movement_date = self.date_order.date() if self.date_order else fields.Date.context_today(self)
        for product_line in gatepass.product_line_ids.filtered("sale_order_line_id"):
            quantity = product_line.actual_inward_qty or product_line.estimated_inward_qty
            if quantity <= 0:
                continue
            movement = gatepass.gatepass_line_ids.filtered(
                lambda line: line.product_line_id == product_line
                and line.reference == self.name
                and line.movement_type == movement_type
            )[:1]
            movement_vals = {
                "gatepass_id": gatepass.id,
                "product_line_id": product_line.id,
                "movement_date": movement_date,
                "movement_type": movement_type,
                "quantity": quantity,
                "reference": self.name,
            }
            if movement:
                movement.write(movement_vals)
            else:
                self.env["local.gatepass.line"].create(movement_vals)

    def _ensure_sale_gatepasses(self):
        Gatepass = self.env["local.gatepass.log"]
        for order in self:
            company = order.company_id
            if not company.sale_auto_create_gatepass or not order._get_sale_logistics_lines_with_qty():
                continue
            audit_log = order.logistics_audit_log_ids[:1]
            boe = audit_log.source_boe_id or order.logistics_boe_ids[:1]
            existing_gatepass = order.logistics_gatepass_ids.filtered(
                lambda gatepass: not gatepass.sale_order_line_id and not gatepass.purchase_order_line_id
            )[:1]
            if not existing_gatepass and len(order.logistics_gatepass_ids) == 1:
                existing_gatepass = order.logistics_gatepass_ids[:1]
            if existing_gatepass:
                updates = {}
                if order.logistics_shipment_id and existing_gatepass.shipment_id != order.logistics_shipment_id:
                    updates["shipment_id"] = order.logistics_shipment_id.id
                if audit_log and existing_gatepass.audit_log_id != audit_log:
                    updates["audit_log_id"] = audit_log.id
                if existing_gatepass.boe_id != boe:
                    updates["boe_id"] = boe.id if boe else False
                if updates:
                    existing_gatepass.write(updates)
                order._sync_sale_gatepass_product_lines(existing_gatepass)
                order._sync_sale_gatepass_movements(existing_gatepass)
                continue
            if order.logistics_gatepass_ids:
                continue
            gatepass = Gatepass.create(order._prepare_sale_gatepass_vals(audit_log, boe=boe))
            order._sync_sale_gatepass_movements(gatepass)

    def _ensure_sale_logistics_records(self):
        self._sync_logistics_shipment(allow_create=True)
        self._ensure_sale_audit_log()
        self._ensure_sale_boe()
        self._ensure_sale_gatepasses()

    def action_open_logistics_shipment(self):
        self.ensure_one()
        shipments = self.env["shipment.portal.record"].search([("sale_order_id", "=", self.id)])
        if not shipments:
            if self.state not in ("sale", "done"):
                raise UserError(_("Confirm the sale order first to prepare its delivery and logistics flow."))
            raise UserError(_("Use the Generate Logistics button on the related delivery order to create the shipment."))
        action = self.env.ref("customs_logistics_manager.action_shipment_portal_record").read()[0]
        action["domain"] = [("id", "in", shipments.ids)]
        if len(shipments) == 1:
            action["view_mode"] = "form"
            action["views"] = [(False, "form")]
            action["res_id"] = shipments.id
        return action

    def action_open_logistics_audits(self):
        self.ensure_one()
        if not self.logistics_audit_log_ids:
            raise UserError(_("No customs audit log is linked to this sale order yet."))
        action = self.env.ref("customs_logistics_manager.action_customs_audit_log").read()[0]
        action["domain"] = [("id", "in", self.logistics_audit_log_ids.ids)]
        if len(self.logistics_audit_log_ids) == 1:
            action["view_mode"] = "form"
            action["res_id"] = self.logistics_audit_log_ids.id
        return action

    def action_open_logistics_boes(self):
        self.ensure_one()
        if not self.logistics_boe_ids:
            raise UserError(_("No bill of exit is linked to this sale order yet."))
        return self.env["boe.log"]._get_boe_window_action(self.logistics_boe_ids, direction="export")

    def action_open_logistics_gatepasses(self):
        self.ensure_one()
        if not self.logistics_gatepass_ids:
            raise UserError(_("No gatepass is linked to this sale order yet."))
        action = self.env.ref("customs_logistics_manager.action_local_gatepass_log").read()[0]
        action["domain"] = [("id", "in", self.logistics_gatepass_ids.ids)]
        if len(self.logistics_gatepass_ids) == 1:
            action["view_mode"] = "form"
            action["res_id"] = self.logistics_gatepass_ids.id
        return action
