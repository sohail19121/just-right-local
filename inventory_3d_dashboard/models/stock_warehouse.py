from collections import defaultdict

from odoo import api, fields, models


class StockWarehouse(models.Model):
    _inherit = "stock.warehouse"

    @api.model
    def get_inventory_3d_dashboard_data(self):
        """Return live inventory data grouped as Warehouse -> Location -> Products.

        All internal locations are returned, including 0 quantity locations.
        Product rows are aggregated from non-zero quants.
        """
        now_utc = fields.Datetime.now()
        now_local = fields.Datetime.context_timestamp(self, now_utc)
        updated_at_label = now_local.strftime("%d %b %Y, %I:%M:%S %p")

        warehouses = self.search([])
        if not warehouses:
            return {
                "warehouses": [],
                "updated_at": now_utc.isoformat(),
                "updated_at_label": updated_at_label,
            }

        root_location_ids = warehouses.mapped("view_location_id").ids
        all_desc_locations = self.env["stock.location"].search([
            ("id", "child_of", root_location_ids),
        ])
        internal_locations = all_desc_locations.filtered(lambda loc: loc.usage == "internal")

        groups = self.env["stock.quant"]._read_group(
            domain=[
                ("location_id", "in", internal_locations.ids),
                ("quantity", "!=", 0),
            ],
            groupby=["location_id", "product_id"],
            aggregates=["quantity:sum"],
        )

        product_ids = [product.id for _, product, _ in groups if product]
        products = self.env["product.product"].browse(product_ids)
        product_info_map = {
            product.id: {
                "id": product.id,
                "name": product.display_name,
                "default_code": product.default_code or "",
                "uom": product.uom_id.name,
            }
            for product in products
        }

        location_product_map = defaultdict(list)
        location_qty_map = defaultdict(float)

        for location, product, qty in groups:
            if not location or not product or qty == 0:
                continue

            location_id = location.id
            product_id = product.id
            base_info = product_info_map.get(product_id)
            if not base_info:
                continue

            location_product_map[location_id].append({
                **base_info,
                "qty": round(qty, 3),
            })
            location_qty_map[location_id] += qty

        root_by_warehouse = {warehouse.view_location_id.id: warehouse for warehouse in warehouses}
        parent_map = {loc.id: loc.location_id.id for loc in all_desc_locations}
        root_cache = {}

        def _find_root(location_id):
            if location_id in root_cache:
                return root_cache[location_id]
            current = location_id
            visited = []
            while current and current not in root_by_warehouse:
                visited.append(current)
                current = parent_map.get(current)
            for loc_id in visited:
                root_cache[loc_id] = current
            root_cache[location_id] = current
            return current

        locations_by_warehouse = defaultdict(list)
        for location in internal_locations:
            qty = location_qty_map.get(location.id, 0.0)

            root_id = _find_root(location.id)
            warehouse = root_by_warehouse.get(root_id)
            if not warehouse:
                continue

            products_for_location = sorted(
                location_product_map.get(location.id, []),
                key=lambda item: (item["name"], item["id"]),
            )
            locations_by_warehouse[warehouse.id].append({
                "id": location.id,
                "name": location.name,
                "complete_name": location.complete_name,
                "parent_id": location.location_id.id,
                "qty": round(qty, 3),
                "product_count": len(products_for_location),
                "products": products_for_location,
            })

        warehouse_rows = []
        for warehouse in warehouses:
            warehouse_locations = sorted(
                locations_by_warehouse.get(warehouse.id, []),
                key=lambda loc: (loc["complete_name"], loc["id"]),
            )
            total_qty = round(sum(loc["qty"] for loc in warehouse_locations), 3)
            total_products = sum(loc["product_count"] for loc in warehouse_locations)
            warehouse_rows.append({
                "id": warehouse.id,
                "name": warehouse.name,
                "code": warehouse.code,
                "total_qty": total_qty,
                "total_products": total_products,
                "locations": warehouse_locations,
            })

        return {
            "warehouses": warehouse_rows,
            "updated_at": now_utc.isoformat(),
            "updated_at_label": updated_at_label,
        }
