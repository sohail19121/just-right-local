from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from .logistics_constants import SHIPMENT_TYPES, get_boe_quantity_values, get_gatepass_movement_type, get_movement_quantity_values


LOGISTICS_PICKING_FIELDS = (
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
)
LOGISTICS_PICKING_EDIT_ERROR = (
    "Update these logistics details on the linked Sale Order or Purchase Order. "
    "They are read-only on the delivery or receipt."
)


class StockPicking(models.Model):
    _inherit = "stock.picking"

    logistics_shipment_type = fields.Selection(
        selection=SHIPMENT_TYPES,
        string="Shipment Type",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_container_number = fields.Char(
        string="Container Number",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_vessel_name = fields.Char(
        string="Vessel Name",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_flight_number = fields.Char(
        string="Flight Number",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_vehicle_number = fields.Char(
        string="Vehicle Number",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_driver_name = fields.Char(
        string="Driver Name",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_etd = fields.Date(
        string="ETD",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_eta = fields.Date(
        string="ETA",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_port_of_loading = fields.Char(
        string="Loading Place",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_port_of_loading_country_id = fields.Many2one(
        "res.country",
        string="Loading Place Country",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_port_of_discharge = fields.Char(
        string="Discharge Place",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_port_of_discharge_country_id = fields.Many2one(
        "res.country",
        string="Discharge Place Country",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_internal_notes = fields.Text(
        string="Logistics Internal Notes",
        compute="_compute_logistics_order_fields",
        inverse="_inverse_logistics_order_fields",
        readonly=False,
    )
    logistics_responsible_id = fields.Many2one(
        "res.partner",
        string="Responsible",
        tracking=True,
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
    logistics_charge_currency_id = fields.Many2one(
        "res.currency",
        string="Charge Currency",
        related="company_id.currency_id",
        readonly=True,
    )
    logistics_charge_line_ids = fields.One2many(
        "stock.picking.logistics.charge",
        "picking_id",
        string="Logistics Charges",
    )
    logistics_charge_untaxed_amount = fields.Monetary(
        string="Untaxed Amount",
        compute="_compute_logistics_charge_total",
        currency_field="logistics_charge_currency_id",
    )
    logistics_charge_tax_amount = fields.Monetary(
        string="Taxes",
        compute="_compute_logistics_charge_total",
        currency_field="logistics_charge_currency_id",
    )
    logistics_charge_total = fields.Monetary(
        string="Total Charges",
        compute="_compute_logistics_charge_total",
        currency_field="logistics_charge_currency_id",
    )

    def _is_logistics_return_picking(self):
        self.ensure_one()
        return bool(self.return_id)

    def _get_logistics_source_order(self):
        self.ensure_one()
        if self._is_logistics_return_picking():
            return False
        return self.sale_id or self.purchase_id

    def _get_sale_logistics_qty_by_line_id(self):
        self.ensure_one()
        if not self.sale_id:
            return {}
        sale_lines = self.sale_id._get_sale_product_lines()
        quantity_by_line = {line.id: 0.0 for line in sale_lines}
        moves = self.move_ids.filtered(
            lambda move: move.state != "cancel" and move.sale_line_id and move.sale_line_id.id in quantity_by_line
        )
        if self.state == "done":
            moves = moves.filtered(lambda move: move.state == "done" and move.quantity)
            for move in moves:
                quantity_by_line[move.sale_line_id.id] += move.product_uom._compute_quantity(
                    move.quantity,
                    move.sale_line_id.product_uom_id,
                    rounding_method="HALF-UP",
                )
        else:
            for move in moves.filtered(lambda move: move.product_uom_qty):
                quantity_by_line[move.sale_line_id.id] += move.product_uom._compute_quantity(
                    move.product_uom_qty,
                    move.sale_line_id.product_uom_id,
                    rounding_method="HALF-UP",
                )
        return {line_id: quantity for line_id, quantity in quantity_by_line.items() if quantity > 0}

    def _get_sale_logistics_lines_with_qty(self):
        self.ensure_one()
        if not self.sale_id:
            return []
        quantity_by_line = self._get_sale_logistics_qty_by_line_id()
        return [
            (line, quantity_by_line[line.id])
            for line in self.sale_id._get_sale_product_lines()
            if quantity_by_line.get(line.id)
        ]

    def _get_sale_logistics_record_date(self):
        self.ensure_one()
        if self.date_done:
            return fields.Datetime.to_datetime(self.date_done).date()
        if self.scheduled_date:
            return fields.Datetime.to_datetime(self.scheduled_date).date()
        return fields.Date.context_today(self)

    def _get_sale_logistics_invoice_moves(self):
        self.ensure_one()
        if not self.sale_id:
            return self.env["account.move"]
        return self.sale_id.invoice_ids.filtered(
            lambda move: move.move_type in ("out_invoice", "out_refund") and move.state != "cancel"
        )

    def _get_purchase_logistics_qty_by_line_id(self):
        self.ensure_one()
        if not self.purchase_id:
            return {}
        purchase_lines = self.purchase_id._get_purchase_product_lines()
        quantity_by_line = {line.id: 0.0 for line in purchase_lines}
        moves = self.move_ids.filtered(
            lambda move: move.state != "cancel" and move.purchase_line_id and move.purchase_line_id.id in quantity_by_line
        )
        if self.state == "done":
            moves = moves.filtered(lambda move: move.state == "done" and move.quantity)
            for move in moves:
                quantity_by_line[move.purchase_line_id.id] += move.product_uom._compute_quantity(
                    move.quantity,
                    move.purchase_line_id.product_uom_id,
                    rounding_method="HALF-UP",
                )
        else:
            for move in moves.filtered(lambda move: move.product_uom_qty):
                quantity_by_line[move.purchase_line_id.id] += move.product_uom._compute_quantity(
                    move.product_uom_qty,
                    move.purchase_line_id.product_uom_id,
                    rounding_method="HALF-UP",
                )
        return {line_id: quantity for line_id, quantity in quantity_by_line.items() if quantity > 0}

    def _get_purchase_logistics_lines_with_qty(self):
        self.ensure_one()
        if not self.purchase_id:
            return []
        quantity_by_line = self._get_purchase_logistics_qty_by_line_id()
        return [
            (line, quantity_by_line[line.id])
            for line in self.purchase_id._get_purchase_product_lines()
            if quantity_by_line.get(line.id)
        ]

    def _get_purchase_logistics_record_date(self):
        self.ensure_one()
        if self.date_done:
            return fields.Datetime.to_datetime(self.date_done).date()
        if self.scheduled_date:
            return fields.Datetime.to_datetime(self.scheduled_date).date()
        if self.purchase_id:
            return self.purchase_id._get_purchase_date()
        return fields.Date.context_today(self)

    def _get_purchase_logistics_invoice_moves(self):
        self.ensure_one()
        if not self.purchase_id:
            return self.env["account.move"]
        return self.purchase_id.invoice_ids.filtered(
            lambda move: move.move_type in ("in_invoice", "in_refund") and move.state != "cancel"
        )

    def _get_purchase_receipt_logistics_records(self, model_name):
        self.ensure_one()
        if not self.purchase_id:
            return self.env[model_name]
        order_field_by_model = {
            "shipment.portal.record": "purchase_order_id",
            "customs.audit.log": "source_purchase_order_id",
            "boe.log": "purchase_order_id",
            "local.gatepass.log": "purchase_order_id",
        }
        order_field = order_field_by_model.get(model_name)
        if not order_field:
            return self.env[model_name]
        records = self.env[model_name].search([("picking_id", "=", self.id)])
        if records:
            return records
        legacy_records = self.env[model_name].search(
            [
                (order_field, "=", self.purchase_id.id),
                ("picking_id", "=", False),
            ]
        )
        return legacy_records if len(legacy_records) == 1 else self.env[model_name]

    def _get_logistics_shipments_to_sync(self):
        shipments = self.env["shipment.portal.record"]
        for picking in self:
            if picking._is_logistics_return_picking():
                continue
            if picking.sale_id:
                shipments |= self.env["shipment.portal.record"].search([("picking_id", "=", picking.id)])
                continue
            shipments |= picking._get_purchase_receipt_logistics_records("shipment.portal.record")
        return shipments

    def _prepare_sale_shipment_vals(self):
        self.ensure_one()
        sale_order = self.sale_id
        company = self.company_id
        shipment_date = self.logistics_etd or self._get_sale_logistics_record_date()
        invoice_moves = self._get_sale_logistics_invoice_moves()
        vals = {
            "partner_id": sale_order.partner_id.id,
            "responsible_id": self.logistics_responsible_id.id,
            "shipment_type": self.logistics_shipment_type or company.sale_shipment_type,
            "sale_order_id": sale_order.id,
            "picking_id": self.id,
            "company_id": company.id,
            "currency_id": sale_order.currency_id.id,
            "payment_term_id": sale_order.payment_term_id.id,
            "incoterm_id": sale_order.incoterm.id,
            "incoterm_location": sale_order.incoterm_location,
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
            "internal_notes": self.logistics_internal_notes or _("Auto-created from Delivery %s for Sale Order %s.") % (self.name, sale_order.name),
        }
        if invoice_moves:
            vals["invoice_ids"] = [(6, 0, invoice_moves.ids)]
        return vals

    def _prepare_sale_boe_logistics_vals(self):
        self.ensure_one()
        shipment_type = self.logistics_shipment_type
        is_sea = shipment_type in ("export_sea", "import_sea")
        is_air = shipment_type in ("export_air", "import_air")
        is_land = shipment_type in ("export_land", "import_land")
        return {
            "shipment_type": shipment_type or False,
            "port_of_entry": self.logistics_port_of_discharge or False,
            "port_of_exit": self.logistics_port_of_loading or False,
            "vessel_name": self.logistics_vessel_name if is_sea else False,
            "flight_number": self.logistics_flight_number if is_air else False,
            "vehicle_number": self.logistics_vehicle_number if is_land else False,
            "driver_name": self.logistics_driver_name if is_land else False,
            "container_numbers": self.logistics_container_number if is_sea else False,
        }

    def _prepare_sale_audit_vals(self, shipment):
        self.ensure_one()
        sale_order = self.sale_id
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
                        "date": self._get_sale_logistics_record_date(),
                        "description": line.product_id.display_name,
                        "inward_qty": qty_vals["inward_qty"],
                        "outward_qty": qty_vals["outward_qty"],
                        "reference": self.name,
                    },
                )
            )
        first_line = line_quantities[0][0] if len(line_quantities) == 1 else False
        invoice_moves = self._get_sale_logistics_invoice_moves()
        vals = {
            "movement_type_id": movement_type.id,
            "movement_type": movement_type.legacy_code or movement_type.name,
            "product_id": first_line.product_id.id if first_line else False,
            "product_category_id": first_line.product_id.categ_id.id if first_line else False,
            "uom_id": first_line.product_uom_id.id if first_line else False,
            "date": self._get_sale_logistics_record_date(),
            "reference_number": self.name,
            "partner_id": sale_order.partner_id.id,
            "company_id": company.id,
            "currency_id": sale_order.currency_id.id,
            "declared_value": total_declared_value,
            "remarks": _("Auto-created from Delivery %s for Sale Order %s.") % (self.name, sale_order.name),
            "shipment_id": shipment.id,
            "picking_id": self.id,
            "source_sale_order_id": sale_order.id,
            "product_line_ids": product_lines,
            "audit_line_ids": audit_lines,
        }
        if len(invoice_moves) == 1:
            vals["source_invoice_id"] = invoice_moves.id
        return vals

    def _prepare_sale_boe_vals(self, shipment, audit_log):
        self.ensure_one()
        sale_order = self.sale_id
        company = self.company_id
        boe_type = company._get_sale_boe_type_record()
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
        sequence = self.env["ir.sequence"]
        invoice_moves = self._get_sale_logistics_invoice_moves()
        vals = {
            "boe_type_id": boe_type.id,
            "boe_type": boe_type.legacy_code or boe_type.name,
            "boe_number": sequence.next_by_code("boe.log") or sale_order.name,
            "boe_date": self._get_sale_logistics_record_date(),
            "customs_authority": _("Auto from Delivery"),
            "company_id": company.id,
            "currency_id": sale_order.currency_id.id,
            "incoterm_id": sale_order.incoterm.id,
            "incoterm_location": sale_order.incoterm_location,
            "shipment_id": shipment.id,
            "picking_id": self.id,
            "sale_order_id": sale_order.id,
            "related_audit_log_ids": [(6, 0, audit_log.ids)],
            "product_ids": boe_lines,
            "remarks": _("Auto-created from Delivery %s for Sale Order %s.") % (self.name, sale_order.name),
            **self._prepare_sale_boe_logistics_vals(),
        }
        if len(invoice_moves) == 1:
            vals["invoice_id"] = invoice_moves.id
        return vals

    def _prepare_sale_gatepass_product_line_vals(self, line, quantity):
        self.ensure_one()
        return {
            "product_id": line.product_id.id,
            "uom_id": line.product_uom_id.id,
            "estimated_inward_qty": quantity,
            "actual_inward_qty": quantity,
            "sale_order_line_id": line.id,
        }

    def _prepare_sale_gatepass_vals(self, shipment, audit_log, boe=False):
        self.ensure_one()
        sale_order = self.sale_id
        company = self.company_id
        line_quantities = self._get_sale_logistics_lines_with_qty()
        gatepass_type = company._get_sale_gatepass_type_record()
        sequence = self.env["ir.sequence"]
        return {
            "gatepass_type_id": gatepass_type.id,
            "gatepass_number": sequence.next_by_code("local.gatepass.log") or sale_order.name,
            "issue_date": self._get_sale_logistics_record_date(),
            "expiry_date": sale_order.commitment_date or sale_order.expected_date or self._get_sale_logistics_record_date(),
            "company_id": company.id,
            "shipment_id": shipment.id,
            "picking_id": self.id,
            "audit_log_id": audit_log.id if audit_log else False,
            "boe_id": boe.id if boe else False,
            "sale_order_id": sale_order.id,
            "remarks": _("Auto-created from Delivery %s for Sale Order %s.") % (self.name, sale_order.name),
            "product_line_ids": [
                (0, 0, self._prepare_sale_gatepass_product_line_vals(line, quantity))
                for line, quantity in line_quantities
            ],
        }

    def _sync_sale_gatepass_movements(self, gatepass):
        self.ensure_one()
        movement_type = get_gatepass_movement_type(gatepass.sudo().gatepass_type_id or gatepass.gatepass_type)
        movement_date = self._get_sale_logistics_record_date()
        for product_line in gatepass.product_line_ids.filtered("sale_order_line_id"):
            quantity = product_line.actual_inward_qty or product_line.estimated_inward_qty
            if quantity <= 0:
                continue
            self.env["local.gatepass.line"].create(
                {
                    "gatepass_id": gatepass.id,
                    "product_line_id": product_line.id,
                    "movement_date": movement_date,
                    "movement_type": movement_type,
                    "quantity": quantity,
                    "reference": self.name,
                }
            )

    def _ensure_sale_logistics_records(self):
        self.ensure_one()
        if not self.sale_id:
            return
        if not self._get_sale_logistics_lines_with_qty():
            raise UserError(_("No delivery quantities are available on this transfer for logistics generation."))

        Shipment = self.env["shipment.portal.record"]
        Audit = self.env["customs.audit.log"]
        Boe = self.env["boe.log"]
        Gatepass = self.env["local.gatepass.log"]

        shipment = Shipment.search([("picking_id", "=", self.id), ("sale_order_id", "=", self.sale_id.id)], limit=1)
        shipment_vals = self._prepare_sale_shipment_vals()
        if shipment:
            if shipment.state == "draft":
                shipment.write(shipment_vals)
                shipment._sync_product_lines_from_source()
                shipment._sync_charge_lines_from_source_pickings()
        else:
            shipment = Shipment.create(shipment_vals)
        if self.sale_id.logistics_shipment_id != shipment:
            self.sale_id.logistics_shipment_id = shipment.id

        audit = Audit.search([("picking_id", "=", self.id), ("source_sale_order_id", "=", self.sale_id.id)], limit=1)
        audit_vals = self._prepare_sale_audit_vals(shipment)
        audit_product_lines = audit_vals.pop("product_line_ids")
        audit_line_items = audit_vals.pop("audit_line_ids")
        if audit:
            if shipment and not audit.shipment_id:
                audit.write({"shipment_id": shipment.id})
            if audit.state == "draft":
                audit.product_line_ids.unlink()
                audit.audit_line_ids.unlink()
                audit.write(audit_vals)
                audit.write({"product_line_ids": audit_product_lines, "audit_line_ids": audit_line_items})
        else:
            audit = Audit.create(dict(audit_vals, product_line_ids=audit_product_lines, audit_line_ids=audit_line_items))

        boe = Boe.search([("picking_id", "=", self.id), ("sale_order_id", "=", self.sale_id.id)], limit=1)
        boe_vals = self._prepare_sale_boe_vals(shipment, audit)
        boe_product_lines = boe_vals.pop("product_ids")
        if boe:
            if shipment and not boe.shipment_id:
                boe.write({"shipment_id": shipment.id})
            if audit:
                boe.write({"related_audit_log_ids": [(6, 0, audit.ids)]})
            if boe.state == "draft":
                boe.write(dict(boe_vals, product_ids=[(5, 0, 0)] + boe_product_lines))
        else:
            boe = Boe.create(dict(boe_vals, product_ids=boe_product_lines))
        if audit and not audit.source_boe_id:
            audit.write({"source_boe_id": boe.id})

        gatepass = Gatepass.search([("picking_id", "=", self.id), ("sale_order_id", "=", self.sale_id.id)], limit=1)
        gatepass_vals = self._prepare_sale_gatepass_vals(shipment, audit, boe=boe)
        gatepass_product_lines = gatepass_vals.pop("product_line_ids")
        if gatepass:
            updates = {}
            if shipment and gatepass.shipment_id != shipment:
                updates["shipment_id"] = shipment.id
            if audit and gatepass.audit_log_id != audit:
                updates["audit_log_id"] = audit.id
            if gatepass.boe_id != boe:
                updates["boe_id"] = boe.id if boe else False
            if updates:
                gatepass.write(updates)
            if gatepass.state in ("draft", "issued", "in_transit"):
                gatepass.gatepass_line_ids.unlink()
                gatepass.product_line_ids.unlink()
                gatepass.write(gatepass_vals)
                gatepass.write({"product_line_ids": gatepass_product_lines})
                self._sync_sale_gatepass_movements(gatepass)
        else:
            gatepass = Gatepass.create(dict(gatepass_vals, product_line_ids=gatepass_product_lines))
            self._sync_sale_gatepass_movements(gatepass)

    def _prepare_purchase_shipment_vals(self):
        self.ensure_one()
        purchase_order = self.purchase_id
        company = self.company_id
        shipment_date = self.logistics_etd or self._get_purchase_logistics_record_date()
        invoice_moves = self._get_purchase_logistics_invoice_moves()
        vals = {
            "partner_id": purchase_order.partner_id.id,
            "responsible_id": self.logistics_responsible_id.id,
            "shipment_type": self.logistics_shipment_type or company.purchase_shipment_type,
            "purchase_order_id": purchase_order.id,
            "picking_id": self.id,
            "company_id": company.id,
            "currency_id": purchase_order.currency_id.id,
            "payment_term_id": purchase_order.payment_term_id.id,
            "incoterm_id": purchase_order.incoterm_id.id,
            "incoterm_location": purchase_order.incoterm_location,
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
            "internal_notes": self.logistics_internal_notes
            or _("Auto-created from Receipt %s for Purchase Order %s.") % (self.name, purchase_order.name),
        }
        if invoice_moves:
            vals["invoice_ids"] = [(6, 0, invoice_moves.ids)]
        return vals

    def _prepare_purchase_boe_logistics_vals(self):
        self.ensure_one()
        shipment_type = self.logistics_shipment_type
        is_sea = shipment_type in ("export_sea", "import_sea")
        is_air = shipment_type in ("export_air", "import_air")
        is_land = shipment_type in ("export_land", "import_land")
        return {
            "shipment_type": shipment_type or False,
            "port_of_entry": self.logistics_port_of_discharge or False,
            "port_of_exit": self.logistics_port_of_loading or False,
            "vessel_name": self.logistics_vessel_name if is_sea else False,
            "flight_number": self.logistics_flight_number if is_air else False,
            "vehicle_number": self.logistics_vehicle_number if is_land else False,
            "driver_name": self.logistics_driver_name if is_land else False,
            "container_numbers": self.logistics_container_number if is_sea else False,
        }

    def _prepare_purchase_audit_vals(self, shipment):
        self.ensure_one()
        purchase_order = self.purchase_id
        company = self.company_id
        line_quantities = self._get_purchase_logistics_lines_with_qty()
        movement_type = self.env["audit.movement.type"].sudo()._get_purchase_trigger_type()
        product_lines = []
        audit_lines = []
        total_declared_value = 0.0
        for line, quantity in line_quantities:
            qty_vals = get_movement_quantity_values(movement_type, quantity)
            total_declared_value += (
                line.price_subtotal * (quantity / line.product_qty)
                if line.product_qty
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
                        "date": self._get_purchase_logistics_record_date(),
                        "description": line.product_id.display_name,
                        "inward_qty": qty_vals["inward_qty"],
                        "outward_qty": qty_vals["outward_qty"],
                        "reference": self.name,
                    },
                )
            )
        first_line = line_quantities[0][0] if len(line_quantities) == 1 else False
        invoice_moves = self._get_purchase_logistics_invoice_moves()
        vals = {
            "movement_type_id": movement_type.id,
            "movement_type": movement_type.legacy_code or movement_type.name,
            "product_id": first_line.product_id.id if first_line else False,
            "product_category_id": first_line.product_id.categ_id.id if first_line else False,
            "uom_id": first_line.product_uom_id.id if first_line else False,
            "date": self._get_purchase_logistics_record_date(),
            "reference_number": self.name,
            "partner_id": purchase_order.partner_id.id,
            "company_id": company.id,
            "currency_id": purchase_order.currency_id.id,
            "declared_value": total_declared_value,
            "remarks": _("Auto-created from Receipt %s for Purchase Order %s.") % (self.name, purchase_order.name),
            "shipment_id": shipment.id,
            "picking_id": self.id,
            "source_purchase_order_id": purchase_order.id,
            "product_line_ids": product_lines,
            "audit_line_ids": audit_lines,
        }
        if len(invoice_moves) == 1:
            vals["source_invoice_id"] = invoice_moves.id
        return vals

    def _prepare_purchase_boe_vals(self, shipment, audit_log):
        self.ensure_one()
        purchase_order = self.purchase_id
        company = self.company_id
        boe_type = company._get_purchase_boe_type_record()
        boe_lines = []
        for line, quantity in self._get_purchase_logistics_lines_with_qty():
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
        sequence = self.env["ir.sequence"]
        invoice_moves = self._get_purchase_logistics_invoice_moves()
        vals = {
            "boe_type_id": boe_type.id,
            "boe_type": boe_type.legacy_code or boe_type.name,
            "boe_number": sequence.next_by_code("boe.log") or purchase_order.name,
            "boe_date": self._get_purchase_logistics_record_date(),
            "customs_authority": _("Auto from Receipt"),
            "company_id": company.id,
            "currency_id": purchase_order.currency_id.id,
            "incoterm_id": purchase_order.incoterm_id.id,
            "incoterm_location": purchase_order.incoterm_location,
            "shipment_id": shipment.id,
            "picking_id": self.id,
            "purchase_order_id": purchase_order.id,
            "related_audit_log_ids": [(6, 0, audit_log.ids)],
            "product_ids": boe_lines,
            "remarks": _("Auto-created from Receipt %s for Purchase Order %s.") % (self.name, purchase_order.name),
            **self._prepare_purchase_boe_logistics_vals(),
        }
        if len(invoice_moves) == 1:
            vals["invoice_id"] = invoice_moves.id
        return vals

    def _prepare_purchase_gatepass_product_line_vals(self, line, quantity):
        self.ensure_one()
        return {
            "product_id": line.product_id.id,
            "uom_id": line.product_uom_id.id,
            "estimated_inward_qty": quantity,
            "actual_inward_qty": quantity,
            "purchase_order_line_id": line.id,
        }

    def _prepare_purchase_gatepass_vals(self, shipment, audit_log, boe=False):
        self.ensure_one()
        purchase_order = self.purchase_id
        company = self.company_id
        line_quantities = self._get_purchase_logistics_lines_with_qty()
        gatepass_type = company._get_purchase_gatepass_type_record()
        sequence = self.env["ir.sequence"]
        return {
            "gatepass_type_id": gatepass_type.id,
            "gatepass_number": sequence.next_by_code("local.gatepass.log") or purchase_order.name,
            "issue_date": self._get_purchase_logistics_record_date(),
            "expiry_date": purchase_order._get_purchase_date(),
            "company_id": company.id,
            "shipment_id": shipment.id,
            "picking_id": self.id,
            "audit_log_id": audit_log.id if audit_log else False,
            "boe_id": boe.id if boe else False,
            "purchase_order_id": purchase_order.id,
            "remarks": _("Auto-created from Receipt %s for Purchase Order %s.") % (self.name, purchase_order.name),
            "product_line_ids": [
                (0, 0, self._prepare_purchase_gatepass_product_line_vals(line, quantity))
                for line, quantity in line_quantities
            ],
        }

    def _sync_purchase_gatepass_movements(self, gatepass):
        self.ensure_one()
        movement_type = get_gatepass_movement_type(gatepass.sudo().gatepass_type_id or gatepass.gatepass_type)
        movement_date = self._get_purchase_logistics_record_date()
        for product_line in gatepass.product_line_ids.filtered("purchase_order_line_id"):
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

    def _ensure_purchase_logistics_records(self):
        self.ensure_one()
        if not self.purchase_id:
            return
        if not self._get_purchase_logistics_lines_with_qty():
            raise UserError(_("No receipt quantities are available on this transfer for logistics generation."))

        Shipment = self.env["shipment.portal.record"]
        Audit = self.env["customs.audit.log"]
        Boe = self.env["boe.log"]
        Gatepass = self.env["local.gatepass.log"]

        shipment = Shipment.search([("picking_id", "=", self.id), ("purchase_order_id", "=", self.purchase_id.id)], limit=1)
        if not shipment:
            shipment = self._get_purchase_receipt_logistics_records("shipment.portal.record").filtered(
                lambda record: not record.picking_id and record.state == "draft"
            )[:1]
        shipment_vals = self._prepare_purchase_shipment_vals()
        if shipment:
            shipment_updates = dict(shipment_vals)
            if not shipment.picking_id:
                shipment_updates["picking_id"] = self.id
            if shipment.state == "draft":
                shipment.write(shipment_updates)
                shipment._sync_product_lines_from_source()
                shipment._sync_charge_lines_from_source_pickings()
        else:
            shipment = Shipment.create(shipment_vals)
        if self.purchase_id.logistics_shipment_id != shipment:
            self.purchase_id.logistics_shipment_id = shipment.id

        audit = Audit.search([("picking_id", "=", self.id), ("source_purchase_order_id", "=", self.purchase_id.id)], limit=1)
        if not audit:
            audit = self._get_purchase_receipt_logistics_records("customs.audit.log").filtered(
                lambda record: not record.picking_id and record.state == "draft"
            )[:1]
        audit_vals = self._prepare_purchase_audit_vals(shipment)
        audit_product_lines = audit_vals.pop("product_line_ids")
        audit_line_items = audit_vals.pop("audit_line_ids")
        if audit:
            updates = {}
            if shipment and not audit.shipment_id:
                updates["shipment_id"] = shipment.id
            if not audit.picking_id:
                updates["picking_id"] = self.id
            if updates:
                audit.write(updates)
            if audit.state == "draft":
                audit.product_line_ids.unlink()
                audit.audit_line_ids.unlink()
                audit.write(audit_vals)
                audit.write({"product_line_ids": audit_product_lines, "audit_line_ids": audit_line_items})
        else:
            audit = Audit.create(dict(audit_vals, product_line_ids=audit_product_lines, audit_line_ids=audit_line_items))

        boe = Boe.search([("picking_id", "=", self.id), ("purchase_order_id", "=", self.purchase_id.id)], limit=1)
        if not boe:
            boe = self._get_purchase_receipt_logistics_records("boe.log").filtered(
                lambda record: not record.picking_id and record.state == "draft"
            )[:1]
        boe_vals = self._prepare_purchase_boe_vals(shipment, audit)
        boe_product_lines = boe_vals.pop("product_ids")
        if boe:
            updates = {}
            if shipment and not boe.shipment_id:
                updates["shipment_id"] = shipment.id
            if not boe.picking_id:
                updates["picking_id"] = self.id
            if audit:
                updates["related_audit_log_ids"] = [(6, 0, audit.ids)]
            if updates:
                boe.write(updates)
            if boe.state == "draft":
                boe.write(dict(boe_vals, product_ids=[(5, 0, 0)] + boe_product_lines))
        else:
            boe = Boe.create(dict(boe_vals, product_ids=boe_product_lines))
        if audit and not audit.source_boe_id:
            audit.write({"source_boe_id": boe.id})

        gatepass = Gatepass.search([("picking_id", "=", self.id), ("purchase_order_id", "=", self.purchase_id.id)], limit=1)
        if not gatepass:
            gatepass = self._get_purchase_receipt_logistics_records("local.gatepass.log").filtered(
                lambda record: not record.picking_id and record.state in ("draft", "issued", "in_transit")
            )[:1]
        gatepass_vals = self._prepare_purchase_gatepass_vals(shipment, audit, boe=boe)
        gatepass_product_lines = gatepass_vals.pop("product_line_ids")
        if gatepass:
            updates = {}
            if shipment and gatepass.shipment_id != shipment:
                updates["shipment_id"] = shipment.id
            if not gatepass.picking_id:
                updates["picking_id"] = self.id
            if audit and gatepass.audit_log_id != audit:
                updates["audit_log_id"] = audit.id
            if gatepass.boe_id != boe:
                updates["boe_id"] = boe.id if boe else False
            if updates:
                gatepass.write(updates)
            if gatepass.state in ("draft", "issued", "in_transit"):
                gatepass.gatepass_line_ids.unlink()
                gatepass.product_line_ids.unlink()
                gatepass.write(gatepass_vals)
                gatepass.write({"product_line_ids": gatepass_product_lines})
                self._sync_purchase_gatepass_movements(gatepass)
        else:
            gatepass = Gatepass.create(dict(gatepass_vals, product_line_ids=gatepass_product_lines))
            self._sync_purchase_gatepass_movements(gatepass)

    def _sync_logistics_shipment_charges(self):
        shipments = self._get_logistics_shipments_to_sync()
        if shipments:
            shipments._sync_charge_lines_from_source_pickings()

    def _sync_logistics_shipment_responsible(self):
        for picking in self:
            shipments = picking._get_logistics_shipments_to_sync()
            if shipments:
                shipments.write({"responsible_id": picking.logistics_responsible_id.id})

    @api.depends(
        "return_id",
        "sale_id",
        "purchase_id",
        *(f"sale_id.{field_name}" for field_name in LOGISTICS_PICKING_FIELDS),
        *(f"purchase_id.{field_name}" for field_name in LOGISTICS_PICKING_FIELDS),
    )
    def _compute_logistics_order_fields(self):
        for picking in self:
            source_order = picking._get_logistics_source_order()
            for field_name in LOGISTICS_PICKING_FIELDS:
                picking[field_name] = source_order[field_name] if source_order else False

    def _inverse_logistics_order_fields(self):
        for picking in self:
            source_order = picking._get_logistics_source_order()
            if not source_order:
                continue
            vals = {}
            for field_name in LOGISTICS_PICKING_FIELDS:
                picking_value = picking[field_name] or False
                source_value = source_order[field_name] or False
                if picking_value != source_value:
                    vals[field_name] = picking_value
            if vals:
                if not self.env.context.get("allow_picking_logistics_order_edit"):
                    raise UserError(_(LOGISTICS_PICKING_EDIT_ERROR))
                source_order.write(vals)

    @api.depends(
        "logistics_charge_line_ids.amount_subtotal",
        "logistics_charge_line_ids.amount_tax",
        "logistics_charge_line_ids.amount_total",
    )
    def _compute_logistics_charge_total(self):
        for picking in self:
            picking.logistics_charge_untaxed_amount = sum(picking.logistics_charge_line_ids.mapped("amount_subtotal"))
            picking.logistics_charge_tax_amount = sum(picking.logistics_charge_line_ids.mapped("amount_tax"))
            picking.logistics_charge_total = sum(picking.logistics_charge_line_ids.mapped("amount_total"))

    @api.depends(
        "return_id",
        "sale_id.logistics_shipment_id",
        "sale_id.logistics_audit_log_ids",
        "sale_id.logistics_boe_ids",
        "sale_id.logistics_gatepass_ids",
        "purchase_id.logistics_shipment_id",
        "purchase_id.logistics_audit_log_ids",
        "purchase_id.logistics_boe_ids",
        "purchase_id.logistics_gatepass_ids",
    )
    def _compute_logistics_counts(self):
        Shipment = self.env["shipment.portal.record"]
        Audit = self.env["customs.audit.log"]
        Boe = self.env["boe.log"]
        Gatepass = self.env["local.gatepass.log"]
        for picking in self:
            source_order = picking._get_logistics_source_order()
            if not source_order:
                picking.logistics_shipment_count = 0
                picking.logistics_audit_count = 0
                picking.logistics_boe_count = 0
                picking.logistics_gatepass_count = 0
                continue
            if picking.sale_id:
                picking.logistics_shipment_count = Shipment.search_count([("picking_id", "=", picking.id)])
                picking.logistics_audit_count = Audit.search_count([("picking_id", "=", picking.id)])
                picking.logistics_boe_count = Boe.search_count([("picking_id", "=", picking.id)])
                picking.logistics_gatepass_count = Gatepass.search_count([("picking_id", "=", picking.id)])
            else:
                picking.logistics_shipment_count = len(picking._get_purchase_receipt_logistics_records("shipment.portal.record"))
                picking.logistics_audit_count = len(picking._get_purchase_receipt_logistics_records("customs.audit.log"))
                picking.logistics_boe_count = len(picking._get_purchase_receipt_logistics_records("boe.log"))
                picking.logistics_gatepass_count = len(picking._get_purchase_receipt_logistics_records("local.gatepass.log"))

    def action_generate_logistics_records(self):
        self.ensure_one()
        source_order = self._get_logistics_source_order()
        if not source_order or self.picking_type_code not in ("incoming", "outgoing"):
            raise UserError(_("This transfer is not linked to a sale delivery or purchase receipt."))
        if self.state != "done":
            raise UserError(_("Validate the receipt or delivery before generating logistics records."))
        if self.sale_id:
            self._ensure_sale_logistics_records()
        else:
            self._ensure_purchase_logistics_records()
        self._sync_logistics_shipment_responsible()
        self._sync_logistics_shipment_charges()
        return {"type": "ir.actions.client", "tag": "reload"}

    def write(self, vals):
        shipments_to_sync = self.env["shipment.portal.record"]
        sync_keys = {"state", "sale_id", "purchase_id", "picking_type_id", "logistics_responsible_id"}
        if sync_keys & set(vals):
            shipments_to_sync = self._get_logistics_shipments_to_sync()
        result = super().write(vals)
        if sync_keys & set(vals):
            shipments_to_sync |= self._get_logistics_shipments_to_sync()
            if shipments_to_sync:
                self._sync_logistics_shipment_responsible()
                shipments_to_sync._sync_charge_lines_from_source_pickings()
        return result

    def unlink(self):
        shipments_to_sync = self._get_logistics_shipments_to_sync()
        result = super().unlink()
        if shipments_to_sync:
            shipments_to_sync._sync_charge_lines_from_source_pickings()
        return result

    def action_open_logistics_shipment(self):
        self.ensure_one()
        if self.sale_id:
            shipments = self.env["shipment.portal.record"].search([("picking_id", "=", self.id)])
            if not shipments:
                raise UserError(_("No logistics shipment is linked to this delivery yet."))
            action = self.env.ref("customs_logistics_manager.action_shipment_portal_record").read()[0]
            action["domain"] = [("id", "in", shipments.ids)]
            if len(shipments) == 1:
                action["view_mode"] = "form"
                action["views"] = [(False, "form")]
                action["res_id"] = shipments.id
            return action
        if self.purchase_id:
            shipments = self._get_purchase_receipt_logistics_records("shipment.portal.record")
            if not shipments:
                raise UserError(_("No logistics shipment is linked to this receipt yet."))
            action = self.env.ref("customs_logistics_manager.action_shipment_portal_record").read()[0]
            action["domain"] = [("id", "in", shipments.ids)]
            if len(shipments) == 1:
                action["view_mode"] = "form"
                action["views"] = [(False, "form")]
                action["res_id"] = shipments.id
            return action
        source_order = self._get_logistics_source_order()
        if not source_order:
            raise UserError(_("This transfer is not linked to a sale or purchase order."))
        return source_order.action_open_logistics_shipment()

    def action_open_logistics_audits(self):
        self.ensure_one()
        if self.sale_id:
            audits = self.env["customs.audit.log"].search([("picking_id", "=", self.id)])
            if not audits:
                raise UserError(_("No customs audit log is linked to this delivery yet."))
            action = self.env.ref("customs_logistics_manager.action_customs_audit_log").read()[0]
            action["domain"] = [("id", "in", audits.ids)]
            if len(audits) == 1:
                action["view_mode"] = "form"
                action["res_id"] = audits.id
            return action
        if self.purchase_id:
            audits = self._get_purchase_receipt_logistics_records("customs.audit.log")
            if not audits:
                raise UserError(_("No customs audit log is linked to this receipt yet."))
            action = self.env.ref("customs_logistics_manager.action_customs_audit_log").read()[0]
            action["domain"] = [("id", "in", audits.ids)]
            if len(audits) == 1:
                action["view_mode"] = "form"
                action["res_id"] = audits.id
            return action
        source_order = self._get_logistics_source_order()
        if not source_order:
            raise UserError(_("This transfer is not linked to a sale or purchase order."))
        return source_order.action_open_logistics_audits()

    def action_open_logistics_boes(self):
        self.ensure_one()
        if self.sale_id:
            boes = self.env["boe.log"].search([("picking_id", "=", self.id)])
            if not boes:
                raise UserError(_("No bill of exit is linked to this delivery yet."))
            return self.env["boe.log"]._get_boe_window_action(boes, direction="export")
        if self.purchase_id:
            boes = self._get_purchase_receipt_logistics_records("boe.log")
            if not boes:
                raise UserError(_("No bill of entry is linked to this receipt yet."))
            return self.env["boe.log"]._get_boe_window_action(boes, direction="import")
        source_order = self._get_logistics_source_order()
        if not source_order:
            raise UserError(_("This transfer is not linked to a sale or purchase order."))
        return source_order.action_open_logistics_boes()

    def action_open_logistics_gatepasses(self):
        self.ensure_one()
        if self.sale_id:
            gatepasses = self.env["local.gatepass.log"].search([("picking_id", "=", self.id)])
            if not gatepasses:
                raise UserError(_("No gatepass is linked to this delivery yet."))
            action = self.env.ref("customs_logistics_manager.action_local_gatepass_log").read()[0]
            action["domain"] = [("id", "in", gatepasses.ids)]
            if len(gatepasses) == 1:
                action["view_mode"] = "form"
                action["res_id"] = gatepasses.id
            return action
        if self.purchase_id:
            gatepasses = self._get_purchase_receipt_logistics_records("local.gatepass.log")
            if not gatepasses:
                raise UserError(_("No gatepass is linked to this receipt yet."))
            action = self.env.ref("customs_logistics_manager.action_local_gatepass_log").read()[0]
            action["domain"] = [("id", "in", gatepasses.ids)]
            if len(gatepasses) == 1:
                action["view_mode"] = "form"
                action["res_id"] = gatepasses.id
            return action
        source_order = self._get_logistics_source_order()
        if not source_order:
            raise UserError(_("This transfer is not linked to a sale or purchase order."))
        return source_order.action_open_logistics_gatepasses()


class StockPickingLogisticsCharge(models.Model):
    _name = "stock.picking.logistics.charge"
    _description = "Stock Picking Logistics Charge"
    _order = "sequence, id"
    _check_company_auto = True

    sequence = fields.Integer(default=10)
    picking_id = fields.Many2one(
        "stock.picking",
        string="Transfer",
        required=True,
        ondelete="cascade",
        check_company=True,
        index=True,
    )
    company_id = fields.Many2one(related="picking_id.company_id", store=True, index=True)
    currency_id = fields.Many2one(related="company_id.currency_id", store=True, readonly=True)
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
        "stock_picking_logistics_charge_tax_rel",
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

    def _prepare_charge_defaults(self, charge_product):
        self.ensure_one()
        return {
            "description": self._get_default_description(charge_product),
            "uom_id": charge_product.uom_id.id,
            "price_unit": charge_product.list_price,
            "tax_ids": self._get_default_taxes(charge_product),
        }

    @api.depends("quantity", "price_unit", "tax_ids")
    def _compute_amount_total(self):
        for line in self:
            partner = line.picking_id.partner_id or line.picking_id.company_id.partner_id
            taxes_res = line.tax_ids.compute_all(
                line.price_unit,
                currency=line.currency_id,
                quantity=line.quantity,
                product=line.product_id,
                partner=partner,
            )
            line.amount_subtotal = taxes_res["total_excluded"]
            line.amount_tax = taxes_res["total_included"] - taxes_res["total_excluded"]
            line.amount_total = taxes_res["total_included"]

    def _get_default_description(self, charge_product):
        self.ensure_one()
        if self.picking_id.picking_type_code == "incoming":
            return charge_product.description_purchase or charge_product.name
        return charge_product.description_sale or charge_product.name

    def _get_default_taxes(self, charge_product):
        self.ensure_one()
        company = self.company_id or self.env.company
        if self.picking_id.picking_type_code == "incoming":
            taxes = charge_product.supplier_taxes_id
        else:
            taxes = charge_product.taxes_id
        return taxes.filtered(lambda tax: not tax.company_id or tax.company_id == company)

    @api.onchange("charge_product_tmpl_id")
    def _onchange_charge_product_tmpl_id(self):
        for line in self:
            charge_product = line.charge_product_tmpl_id
            if not charge_product:
                continue
            defaults = line._prepare_charge_defaults(charge_product)
            line.description = defaults["description"]
            line.uom_id = defaults["uom_id"]
            line.price_unit = defaults["price_unit"]
            line.tax_ids = defaults["tax_ids"]

    @api.constrains("charge_product_tmpl_id")
    def _check_charge_product_tmpl_id(self):
        for line in self:
            if not line.charge_product_tmpl_id.is_logistics_charge:
                raise ValidationError(_("Only logistics charge products can be used on logistics charges."))
            if line.charge_product_tmpl_id.type != "service":
                raise ValidationError(_("Logistics charges must use service products."))

    @api.constrains("quantity", "price_unit")
    def _check_values(self):
        for line in self:
            if line.quantity < 0 or line.price_unit < 0:
                raise ValidationError(_("Charge quantity and unit price must be zero or greater."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            product = self.env["product.template"].browse(vals["charge_product_tmpl_id"]) if vals.get("charge_product_tmpl_id") else False
            picking = self.env["stock.picking"].browse(vals["picking_id"]) if vals.get("picking_id") else False
            if product and picking:
                line = self.new({"picking_id": picking.id, "charge_product_tmpl_id": product.id})
                defaults = line._prepare_charge_defaults(product)
                vals.setdefault("description", defaults["description"])
                vals.setdefault("uom_id", defaults["uom_id"])
                vals.setdefault("price_unit", defaults["price_unit"])
                vals.setdefault("tax_ids", [(6, 0, defaults["tax_ids"].ids)])
            elif product:
                vals.setdefault("description", product.name)
                vals.setdefault("uom_id", product.uom_id.id)
                vals.setdefault("price_unit", product.list_price)
                vals.setdefault("tax_ids", [(6, 0, product.taxes_id.ids)])
        records = super().create(vals_list)
        records.mapped("picking_id")._sync_logistics_shipment_charges()
        return records

    def write(self, vals):
        pickings_to_sync = self.mapped("picking_id")
        if vals.get("charge_product_tmpl_id"):
            product = self.env["product.template"].browse(vals["charge_product_tmpl_id"])
            for line in self:
                defaults = line._prepare_charge_defaults(product)
                vals.setdefault("description", defaults["description"])
                vals.setdefault("uom_id", defaults["uom_id"])
                vals.setdefault("price_unit", defaults["price_unit"])
                vals.setdefault("tax_ids", [(6, 0, defaults["tax_ids"].ids)])
                break
        result = super().write(vals)
        pickings_to_sync |= self.mapped("picking_id")
        pickings_to_sync._sync_logistics_shipment_charges()
        return result

    def unlink(self):
        pickings_to_sync = self.mapped("picking_id")
        result = super().unlink()
        pickings_to_sync._sync_logistics_shipment_charges()
        return result
