from odoo import _, fields, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    return_reason_ids = fields.Many2many(
        "stock.return.reason",
        "stock_picking_return_reason_rel",
        "picking_id",
        "reason_id",
        string="Return Reasons",
        copy=False,
        tracking=True,
    )
    return_additional_remarks = fields.Text(
        string="Additional Remarks",
        copy=False,
        tracking=True,
    )

    def _get_return_reason_display(self):
        self.ensure_one()
        return ", ".join(self.return_reason_ids.mapped("name"))

    def _get_picking_report_source_order(self):
        self.ensure_one()
        if "sale_id" in self._fields and self.sale_id:
            return self.sale_id
        if "purchase_id" in self._fields and self.purchase_id:
            return self.purchase_id
        if self.return_id:
            return self.return_id._get_picking_report_source_order()
        return False

    def _format_picking_report_place(self, place_name):
        self.ensure_one()
        return place_name or ""

    def _get_picking_report_loading_place_display(self):
        self.ensure_one()
        place_name = getattr(self, "logistics_port_of_loading", False)
        if not place_name and self.return_id:
            return self.return_id._get_picking_report_loading_place_display()
        return self._format_picking_report_place(place_name)

    def _get_picking_report_discharge_place_display(self):
        self.ensure_one()
        place_name = getattr(self, "logistics_port_of_discharge", False)
        if not place_name and self.return_id:
            return self.return_id._get_picking_report_discharge_place_display()
        return self._format_picking_report_place(place_name)

    def _get_picking_report_incoterm_code(self):
        self.ensure_one()
        source_order = self._get_picking_report_source_order()
        if not source_order:
            return ""
        if "incoterm" in source_order._fields and source_order.incoterm:
            return source_order.incoterm.code or source_order.incoterm.display_name or ""
        if "incoterm_id" in source_order._fields and source_order.incoterm_id:
            return (
                source_order.incoterm_id.code
                or source_order.incoterm_id.display_name
                or ""
            )
        return ""

    def _get_picking_report_incoterm_location(self):
        self.ensure_one()
        source_order = self._get_picking_report_source_order()
        if source_order and "incoterm_location" in source_order._fields:
            return source_order.incoterm_location or ""
        return ""

    def _get_picking_report_shipment_details(self):
        self.ensure_one()
        details = []
        loading_place = self._get_picking_report_loading_place_display()
        discharge_place = self._get_picking_report_discharge_place_display()
        incoterm_code = self._get_picking_report_incoterm_code()
        incoterm_location = self._get_picking_report_incoterm_location()

        if loading_place:
            details.append({"label": _("Place of Loading"), "value": loading_place})
        if discharge_place:
            details.append({"label": _("Place of Discharge"), "value": discharge_place})
        if incoterm_code:
            details.append({"label": _("Incoterm"), "value": incoterm_code})
        if incoterm_location:
            details.append({"label": _("Incoterm Location"), "value": incoterm_location})
        return details

    def _get_picking_report_place_details(self):
        self.ensure_one()
        details = []
        loading_place = self._get_picking_report_loading_place_display()
        discharge_place = self._get_picking_report_discharge_place_display()

        if loading_place:
            details.append({"label": _("Place of Loading"), "value": loading_place})
        if discharge_place:
            details.append({"label": _("Place of Discharge"), "value": discharge_place})
        return details
