from odoo import _, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    def _get_sale_report_incoterm_code(self):
        self.ensure_one()
        if "incoterm" in self._fields and self.incoterm:
            return self.incoterm.code or self.incoterm.display_name or ""
        if "incoterm_id" in self._fields and self.incoterm_id:
            return self.incoterm_id.code or self.incoterm_id.display_name or ""
        return ""

    def _get_sale_report_incoterm_location(self):
        self.ensure_one()
        return self.incoterm_location if "incoterm_location" in self._fields else ""

    def _format_sale_report_place(self, place_name):
        self.ensure_one()
        return place_name or ""

    def _get_sale_report_loading_place_display(self):
        self.ensure_one()
        return self._format_sale_report_place(
            getattr(self, "logistics_port_of_loading", False),
        )

    def _get_sale_report_discharge_place_display(self):
        self.ensure_one()
        return self._format_sale_report_place(
            getattr(self, "logistics_port_of_discharge", False),
        )

    def _get_sale_report_shipment_details(self):
        self.ensure_one()
        details = []
        loading_place = self._get_sale_report_loading_place_display()
        discharge_place = self._get_sale_report_discharge_place_display()
        incoterm_code = self._get_sale_report_incoterm_code()
        incoterm_location = self._get_sale_report_incoterm_location()

        if loading_place:
            details.append({"label": _("Place of Loading"), "value": loading_place})
        if discharge_place:
            details.append({"label": _("Place of Discharge"), "value": discharge_place})
        if incoterm_code:
            details.append({"label": _("Incoterm"), "value": incoterm_code})
        if incoterm_location:
            details.append({"label": _("Incoterm Location"), "value": incoterm_location})
        return details

    def _get_sale_portal_shipment_details(self):
        self.ensure_one()
        details = []
        loading_place = self._get_sale_report_loading_place_display()
        discharge_place = self._get_sale_report_discharge_place_display()

        if loading_place:
            details.append({"label": _("Place of Loading"), "value": loading_place})
        if discharge_place:
            details.append({"label": _("Place of Discharge"), "value": discharge_place})
        return details

    def _get_sale_report_incoterm_display(self):
        self.ensure_one()
        if self.env["ir.module.module"].sudo().search_count(
            [("name", "=", "sale_stock"), ("state", "=", "installed")]
        ):
            return ""
        code = self._get_sale_report_incoterm_code()
        location = self._get_sale_report_incoterm_location()
        if location:
            return f"{code}\n{location}" if code else location
        return code
