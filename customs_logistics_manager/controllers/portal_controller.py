from odoo import _, http
from odoo.exceptions import AccessError
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager


class CustomsShipmentPortal(CustomerPortal):
    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "shipment_count" in counters:
            shipment_count = request.env["shipment.portal.record"].search_count(self._prepare_shipment_domain())
            values["shipment_count"] = shipment_count
        return values

    def _prepare_shipment_domain(self):
        partner = request.env.user.partner_id.commercial_partner_id
        return [("partner_id", "child_of", [partner.id])]

    def _get_shipment_searchbar_sortings(self):
        return {
            "etd": {"label": _("ETD"), "order": "etd desc, id desc"},
            "eta": {"label": _("ETA"), "order": "eta desc, id desc"},
            "name": {"label": _("Reference"), "order": "name desc"},
        }

    @http.route("/my/shipments", type="http", auth="user", website=True)
    def portal_my_shipments(self, page=1, sortby="etd", **kw):
        values = self._prepare_portal_layout_values()
        Shipment = request.env["shipment.portal.record"]
        domain = self._prepare_shipment_domain()
        searchbar_sortings = self._get_shipment_searchbar_sortings()
        sortby = sortby if sortby in searchbar_sortings else "etd"
        order = searchbar_sortings[sortby]["order"]

        shipment_count = Shipment.search_count(domain)
        pager = portal_pager(
            url="/my/shipments",
            total=shipment_count,
            page=page,
            step=20,
            url_args={"sortby": sortby},
        )
        shipments = Shipment.search(domain, order=order, limit=20, offset=pager["offset"])
        values.update(
            {
                "page_name": "shipments",
                "shipments": shipments,
                "pager": pager,
                "default_url": "/my/shipments",
                "searchbar_sortings": searchbar_sortings,
                "sortby": sortby,
            }
        )
        return request.render("customs_logistics_manager.portal_shipment_list", values)

    @http.route("/my/shipments/<int:shipment_id>", type="http", auth="user", website=True)
    def portal_shipment_detail(self, shipment_id, **kw):
        shipment = request.env["shipment.portal.record"].browse(shipment_id)
        if not shipment.exists() or shipment.partner_id.commercial_partner_id != request.env.user.partner_id.commercial_partner_id:
            raise AccessError(_("You do not have access to this shipment."))
        values = self._prepare_portal_layout_values()
        values.update(
            {
                "page_name": "shipments",
                "shipment": shipment,
            }
        )
        return request.render("customs_logistics_manager.portal_shipment_detail", values)
