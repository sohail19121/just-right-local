from odoo import _, api, fields, models
from odoo.exceptions import UserError

from .logistics_constants import get_boe_quantity_values


class AccountMove(models.Model):
    _inherit = "account.move"

    shipment_id = fields.Many2one("shipment.portal.record", string="Shipment", tracking=True)
    customs_audit_log_ids = fields.Many2many(
        "customs.audit.log",
        "account_move_customs_audit_rel",
        "move_id",
        "audit_id",
        string="Customs Audit Logs",
    )
    boe_log_ids = fields.Many2many(
        "boe.log",
        "account_move_boe_rel",
        "move_id",
        "boe_id",
        string="BOE Logs",
    )
    shipment_count = fields.Integer(
        string="Shipment Count",
        compute="_compute_linked_record_counts",
    )
    customs_audit_log_count = fields.Integer(
        string="Audit Count",
        compute="_compute_linked_record_counts",
    )
    boe_log_count = fields.Integer(
        string="BOE Count",
        compute="_compute_linked_record_counts",
    )

    @api.depends("shipment_id", "customs_audit_log_ids", "boe_log_ids")
    def _compute_linked_record_counts(self):
        for move in self:
            move.shipment_count = 1 if move.shipment_id else 0
            move.customs_audit_log_count = len(move.customs_audit_log_ids)
            move.boe_log_count = len(move.boe_log_ids)

    def _get_related_sale_orders(self):
        self.ensure_one()
        return self.invoice_line_ids.mapped("sale_line_ids.order_id")

    def _get_purchase_origin_names(self):
        self.ensure_one()
        if not self.invoice_origin:
            return []
        return [origin.strip() for origin in self.invoice_origin.split(",") if origin.strip()]

    def _get_related_purchase_orders(self):
        self.ensure_one()
        purchase_orders = self.invoice_line_ids.mapped("purchase_line_id.order_id")
        if purchase_orders:
            return purchase_orders
        origin_names = self._get_purchase_origin_names()
        if not origin_names:
            return purchase_orders
        return self.env["purchase.order"].search(
            [
                ("name", "in", origin_names),
                ("company_id", "=", self.company_id.id),
            ]
        )

    def _get_related_logistics_shipments(self, sale_orders=False, purchase_orders=False):
        self.ensure_one()
        Shipment = self.env["shipment.portal.record"]
        sale_orders = sale_orders or self._get_related_sale_orders()
        purchase_orders = purchase_orders or self._get_related_purchase_orders()
        shipments = sale_orders.logistics_shipment_id | purchase_orders.logistics_shipment_id
        if sale_orders:
            shipments |= Shipment.search([("sale_order_id", "in", sale_orders.ids)])
        if purchase_orders:
            shipments |= Shipment.search([("purchase_order_id", "in", purchase_orders.ids)])
        return shipments.exists()

    def _prepare_purchase_boe_vals(self, purchase_orders):
        self.ensure_one()
        invoice_lines = self.invoice_line_ids.filtered(lambda line: not line.display_type and line.product_id)
        linked_invoice_lines = invoice_lines.filtered(lambda line: line.purchase_line_id.order_id in purchase_orders)
        if linked_invoice_lines:
            invoice_lines = linked_invoice_lines
        if not invoice_lines:
            return False
        purchase_orders = purchase_orders.exists()
        company = self.company_id
        boe_type = company._get_purchase_boe_type_record()
        sequence = self.env["ir.sequence"]
        shipment = self.shipment_id or purchase_orders[:1].logistics_shipment_id
        audit_logs = purchase_orders.logistics_audit_log_ids
        incoterm_order = purchase_orders.filtered(lambda order: order.incoterm_id or order.incoterm_location)[:1] or purchase_orders[:1]
        boe_lines = []
        for line in invoice_lines:
            qty_vals = get_boe_quantity_values(boe_type, line.quantity)
            boe_lines.append(
                (
                    0,
                    0,
                    {
                        "product_id": line.product_id.id,
                        "hs_code": line.product_id.hs_code or False,
                        "inward_qty": qty_vals["inward_qty"],
                        "outward_qty": qty_vals["outward_qty"],
                        "unit_value": abs(line.price_unit),
                        "uom_id": line.product_uom_id.id or line.product_id.uom_id.id,
                    },
                )
            )
        boe_logistics_vals = self._prepare_purchase_boe_logistics_vals(purchase_orders, shipment=shipment)
        return {
            "boe_type_id": boe_type.id,
            "boe_type": boe_type.legacy_code or boe_type.name,
            "boe_number": sequence.next_by_code("boe.log") or self.name,
            "boe_date": self.invoice_date or fields.Date.context_today(self),
            "customs_authority": _("Auto from Vendor Bill"),
            "company_id": company.id,
            "currency_id": self.currency_id.id,
            "incoterm_id": incoterm_order.incoterm_id.id,
            "incoterm_location": incoterm_order.incoterm_location,
            "shipment_id": shipment.id if shipment else False,
            "purchase_order_id": purchase_orders.id if len(purchase_orders) == 1 else False,
            "invoice_id": self.id,
            "related_audit_log_ids": [(6, 0, audit_logs.ids)],
            "product_ids": boe_lines,
            "remarks": _("Auto-created from vendor bill %s.") % self.name,
            **boe_logistics_vals,
        }

    def _prepare_purchase_boe_logistics_vals(self, purchase_orders, shipment=False):
        self.ensure_one()
        purchase_orders = purchase_orders.exists()
        order = purchase_orders[:1]
        shipment = shipment or self.shipment_id or order.logistics_shipment_id
        shipment_type = shipment.shipment_type if shipment else order.logistics_shipment_type
        is_sea = shipment_type in ("export_sea", "import_sea")
        is_air = shipment_type in ("export_air", "import_air")
        is_land = shipment_type in ("export_land", "import_land")
        return {
            "shipment_type": shipment_type or False,
            "port_of_entry": (shipment.port_of_discharge if shipment else order.logistics_port_of_discharge) or False,
            "port_of_exit": (shipment.port_of_loading if shipment else order.logistics_port_of_loading) or False,
            "vessel_name": (shipment.vessel_name if shipment else order.logistics_vessel_name) if is_sea else False,
            "flight_number": (shipment.flight_number if shipment else order.logistics_flight_number) if is_air else False,
            "vehicle_number": (shipment.vehicle_number if shipment else order.logistics_vehicle_number) if is_land else False,
            "driver_name": (shipment.driver_name if shipment else order.logistics_driver_name) if is_land else False,
            "container_numbers": (
                (shipment.container_number if shipment else order.logistics_container_number) if is_sea else False
            ),
        }

    def _sync_logistics_links_from_orders(self):
        for move in self:
            sale_orders = move._get_related_sale_orders()
            purchase_orders = move._get_related_purchase_orders()
            shipments = move._get_related_logistics_shipments(sale_orders=sale_orders, purchase_orders=purchase_orders)
            if shipments:
                primary_shipment = move.shipment_id or sale_orders[:1].logistics_shipment_id or purchase_orders[:1].logistics_shipment_id or shipments[:1]
                if primary_shipment:
                    move.shipment_id = primary_shipment.id
                shipments.filtered(lambda shipment: move not in shipment.invoice_ids).write({"invoice_ids": [(4, move.id)]})

            audit_logs = sale_orders.logistics_audit_log_ids | purchase_orders.logistics_audit_log_ids
            if audit_logs:
                move.write({"customs_audit_log_ids": [(6, 0, (move.customs_audit_log_ids | audit_logs).ids)]})
                audit_logs.filtered(lambda audit: not audit.source_invoice_id).write({"source_invoice_id": move.id})

            sale_boes = sale_orders.logistics_boe_ids
            if sale_boes:
                move.write({"boe_log_ids": [(6, 0, (move.boe_log_ids | sale_boes).ids)]})
                sale_boes.filtered(lambda boe: not boe.invoice_id).write({"invoice_id": move.id})

            purchase_boes = purchase_orders.logistics_boe_ids
            if purchase_boes:
                move.write({"boe_log_ids": [(6, 0, (move.boe_log_ids | purchase_boes).ids)]})
                purchase_boes.filtered(lambda boe: not boe.invoice_id).write({"invoice_id": move.id})

    def _ensure_purchase_boe_logs(self):
        Boe = self.env["boe.log"]
        for move in self.filtered(lambda rec: rec.state == "posted" and rec.move_type in ("in_invoice", "in_refund")):
            company = move.company_id
            if not company.purchase_auto_create_boe:
                continue
            purchase_orders = move._get_related_purchase_orders()
            if not purchase_orders:
                continue
            linked_purchase_boes = (move.boe_log_ids | purchase_orders.logistics_boe_ids).filtered(
                lambda boe: boe.boe_direction == "import"
            )
            if linked_purchase_boes:
                move.write({"boe_log_ids": [(6, 0, (move.boe_log_ids | linked_purchase_boes).ids)]})
                updates = {}
                shipment = move.shipment_id or purchase_orders[:1].logistics_shipment_id
                if shipment:
                    linked_purchase_boes.filtered(lambda boe: not boe.shipment_id).write({"shipment_id": shipment.id})
                if len(purchase_orders) == 1 and not linked_purchase_boes.purchase_order_id:
                    updates["purchase_order_id"] = purchase_orders.id
                linked_purchase_boes.filtered(lambda boe: not boe.invoice_id).write({"invoice_id": move.id})
                if purchase_orders.logistics_audit_log_ids:
                    updates["related_audit_log_ids"] = [
                        (6, 0, (linked_purchase_boes.related_audit_log_ids | purchase_orders.logistics_audit_log_ids).ids)
                    ]
                if updates:
                    linked_purchase_boes.write(updates)
                draft_boes = linked_purchase_boes.filtered(lambda boe: boe.state == "draft")
                if draft_boes:
                    incoterm_order = purchase_orders.filtered(lambda order: order.incoterm_id or order.incoterm_location)[:1] or purchase_orders[:1]
                    draft_boes.write(
                        {
                            "incoterm_id": incoterm_order.incoterm_id.id,
                            "incoterm_location": incoterm_order.incoterm_location,
                            **move._prepare_purchase_boe_logistics_vals(purchase_orders, shipment=shipment),
                        }
                    )
                if len(purchase_orders.logistics_audit_log_ids) == 1 and not purchase_orders.logistics_audit_log_ids.source_boe_id:
                    purchase_orders.logistics_audit_log_ids.write({"source_boe_id": linked_purchase_boes[:1].id})
                continue
            existing_boes = move.boe_log_ids.filtered(lambda boe: boe.invoice_id == move)
            if existing_boes:
                updates = {}
                shipment = move.shipment_id or purchase_orders[:1].logistics_shipment_id
                if shipment:
                    existing_boes.filtered(lambda boe: not boe.shipment_id).write({"shipment_id": shipment.id})
                if len(purchase_orders) == 1 and not existing_boes.purchase_order_id:
                    updates["purchase_order_id"] = purchase_orders.id
                if purchase_orders.logistics_audit_log_ids:
                    updates["related_audit_log_ids"] = [
                        (6, 0, (existing_boes.related_audit_log_ids | purchase_orders.logistics_audit_log_ids).ids)
                    ]
                if updates:
                    existing_boes.write(updates)
                draft_boes = existing_boes.filtered(lambda boe: boe.state == "draft")
                if draft_boes:
                    incoterm_order = purchase_orders.filtered(lambda order: order.incoterm_id or order.incoterm_location)[:1] or purchase_orders[:1]
                    draft_boes.write(
                        {
                            "incoterm_id": incoterm_order.incoterm_id.id,
                            "incoterm_location": incoterm_order.incoterm_location,
                            **move._prepare_purchase_boe_logistics_vals(purchase_orders, shipment=shipment),
                        }
                    )
                if len(purchase_orders.logistics_audit_log_ids) == 1 and not purchase_orders.logistics_audit_log_ids.source_boe_id:
                    purchase_orders.logistics_audit_log_ids.write({"source_boe_id": existing_boes[:1].id})
                continue
            boe_vals = move._prepare_purchase_boe_vals(purchase_orders)
            if not boe_vals:
                continue
            boe = Boe.create(boe_vals)
            move.write({"boe_log_ids": [(6, 0, (move.boe_log_ids | boe).ids)]})
            if len(purchase_orders.logistics_audit_log_ids) == 1 and not purchase_orders.logistics_audit_log_ids.source_boe_id:
                purchase_orders.logistics_audit_log_ids.write({"source_boe_id": boe.id})

    def action_post(self):
        result = super().action_post()
        posted_moves = self.filtered(lambda move: move.state == "posted")
        posted_moves._sync_logistics_links_from_orders()
        posted_moves._ensure_purchase_boe_logs()
        return result

    def action_open_shipment(self):
        self.ensure_one()
        if not self.shipment_id:
            raise UserError(_("No shipment is linked to this invoice or bill yet."))
        return {
            "type": "ir.actions.act_window",
            "name": _("Shipment"),
            "res_model": "shipment.portal.record",
            "view_mode": "form",
            "res_id": self.shipment_id.id,
        }

    def action_open_customs_audit_logs(self):
        self.ensure_one()
        if not self.customs_audit_log_ids:
            raise UserError(_("No customs audit log is linked to this invoice or bill yet."))
        action = self.env.ref("customs_logistics_manager.action_customs_audit_log").read()[0]
        action["domain"] = [("id", "in", self.customs_audit_log_ids.ids)]
        if len(self.customs_audit_log_ids) == 1:
            action["view_mode"] = "form"
            action["res_id"] = self.customs_audit_log_ids.id
        return action

    def action_open_boe_logs(self):
        self.ensure_one()
        if not self.boe_log_ids:
            raise UserError(_("No BOE is linked to this invoice or bill yet."))
        direction = self.env["boe.log"]._get_boe_action_direction(self.boe_log_ids)
        if not direction and self.move_type in ("in_invoice", "in_refund"):
            direction = "import"
        elif not direction and self.move_type in ("out_invoice", "out_refund"):
            direction = "export"
        return self.env["boe.log"]._get_boe_window_action(self.boe_log_ids, direction=direction)
