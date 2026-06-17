/** @odoo-module */

import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { Component, onWillStart, onWillUnmount, useState } from "@odoo/owl";

class Inventory3DDashboard extends Component {
    static template = "inventory_3d_dashboard.Inventory3DDashboard";
    static props = {
        ...standardActionServiceProps,
    };

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            loading: true,
            warehouses: [],
            selectedWarehouseId: null,
            selectedLocationId: null,
            expandedLocationIds: {},
            warehouseQuery: "",
            locationQuery: "",
            productQuery: "",
            updatedAt: null,
            updatedAtLabel: null,
            lastError: null,
        });

        this.refreshTimer = null;

        onWillStart(async () => {
            await this.loadData();
            this.refreshTimer = setInterval(() => this.loadData(true), 20000);
        });

        onWillUnmount(() => {
            if (this.refreshTimer) {
                clearInterval(this.refreshTimer);
            }
        });
    }

    async loadData(isBackground = false) {
        if (!isBackground) {
            this.state.loading = true;
        }
        try {
            const data = await this.orm.call("stock.warehouse", "get_inventory_3d_dashboard_data", []);
            this.state.warehouses = data.warehouses || [];
            this.state.updatedAt = data.updated_at || null;
            this.state.updatedAtLabel = data.updated_at_label || null;
            this.state.lastError = null;

            this.ensureSelection();
        } catch (error) {
            this.state.lastError = error?.message || _t("Unknown error");
            if (!isBackground) {
                this.notification.add(_t("Unable to load dashboard data. Check access rights and stock data."), {
                    type: "danger",
                });
            }
        } finally {
            this.state.loading = false;
        }
    }

    ensureSelection() {
        if (!this.state.warehouses.length) {
            this.state.selectedWarehouseId = null;
            this.state.selectedLocationId = null;
            this.state.expandedLocationIds = {};
            return;
        }

        const hasWarehouse = this.state.warehouses.some((w) => w.id === this.state.selectedWarehouseId);
        if (!hasWarehouse) {
            this.state.selectedWarehouseId = this.state.warehouses[0].id;
        }

        const locations = this.currentWarehouse?.locations || [];
        const hasLocation = locations.some((l) => l.id === this.state.selectedLocationId);
        if (!hasLocation) {
            this.state.selectedLocationId = locations.length ? locations[0].id : null;
        }
        this.initializeLocationTree();
    }

    get currentWarehouse() {
        return this.state.warehouses.find((w) => w.id === this.state.selectedWarehouseId) || null;
    }

    get currentLocation() {
        if (!this.currentWarehouse) {
            return null;
        }
        return this.currentWarehouse.locations.find((l) => l.id === this.state.selectedLocationId) || null;
    }

    get warehouseCards() {
        return this.state.warehouses.map((warehouse) => ({
            id: warehouse.id,
            name: warehouse.name,
            code: warehouse.code || "-",
            qty: warehouse.total_qty,
            products: warehouse.total_products,
            locations: warehouse.locations.length,
        }));
    }

    get filteredWarehouseCards() {
        const query = (this.state.warehouseQuery || "").trim().toLowerCase();
        let cards = this.warehouseCards;
        if (query) {
            cards = cards.filter((card) => (
                (card.name || "").toLowerCase().includes(query)
                || (card.code || "").toLowerCase().includes(query)
            ));
        }
        return [...cards].sort((a, b) => (
            (b.qty || 0) - (a.qty || 0)
            || (b.locations || 0) - (a.locations || 0)
            || (a.name || "").localeCompare(b.name || "")
        ));
    }

    get locationTreeRows() {
        return this._buildLocationRows(false);
    }

    get allLocationRows() {
        return this._buildLocationRows(true);
    }

    get filteredLocationRows() {
        const query = (this.state.locationQuery || "").trim().toLowerCase();
        const rows = query ? this.allLocationRows : this.locationTreeRows;
        if (!query) {
            return rows;
        }
        return rows.filter((row) => (
            (row.name || "").toLowerCase().includes(query)
            || (row.completeName || "").toLowerCase().includes(query)
            || String(row.qty ?? "").includes(query)
            || String(row.products ?? "").includes(query)
        ));
    }

    _buildLocationRows(expandAll = false) {
        if (!this.currentWarehouse) {
            return [];
        }

        const locations = this.currentWarehouse.locations || [];
        if (!locations.length) {
            return [];
        }

        const byId = new Map(locations.map((location) => [location.id, location]));
        const childrenByParent = new Map();
        for (const location of locations) {
            const parentId = byId.has(location.parent_id) ? location.parent_id : null;
            if (!childrenByParent.has(parentId)) {
                childrenByParent.set(parentId, []);
            }
            childrenByParent.get(parentId).push(location);
        }

        for (const children of childrenByParent.values()) {
            children.sort((a, b) => (a.complete_name || "").localeCompare(b.complete_name || "") || a.id - b.id);
        }

        const rows = [];
        const walk = (parentId, depth) => {
            const children = childrenByParent.get(parentId) || [];
            for (const location of children) {
                const descendants = childrenByParent.get(location.id) || [];
                const hasChildren = descendants.length > 0;
                const expanded = expandAll || !!this.state.expandedLocationIds[location.id];
                rows.push({
                    id: location.id,
                    name: location.name,
                    completeName: location.complete_name,
                    qty: location.qty,
                    products: location.product_count,
                    depth,
                    hasChildren,
                    expanded,
                });
                if (hasChildren && (expandAll || expanded)) {
                    walk(location.id, depth + 1);
                }
            }
        };
        walk(null, 0);
        return rows;
    }

    get productRows() {
        if (!this.currentLocation) {
            return [];
        }
        return this.currentLocation.products.map((product) => ({
            key: product.id,
            name: product.name,
            reference: product.default_code || "-",
            qty: product.qty,
            uom: product.uom,
            location: this.currentLocation.complete_name,
        }));
    }

    get filteredProductRows() {
        const query = (this.state.productQuery || "").trim().toLowerCase();
        if (!query) {
            return this.productRows;
        }
        return this.productRows.filter((row) => (
            (row.name || "").toLowerCase().includes(query)
            || (row.reference || "").toLowerCase().includes(query)
            || (row.location || "").toLowerCase().includes(query)
            || (row.uom || "").toLowerCase().includes(query)
            || String(row.qty ?? "").includes(query)
        ));
    }

    get summary() {
        const warehouseCount = this.state.warehouses.length;
        const locationCount = this.state.warehouses.reduce((acc, item) => acc + (item.locations?.length || 0), 0);
        const productCount = this.state.warehouses.reduce((acc, item) => acc + (item.total_products || 0), 0);
        const totalQty = this.state.warehouses.reduce((acc, item) => acc + (item.total_qty || 0), 0);
        return {
            warehouseCount,
            locationCount,
            productCount,
            totalQty,
        };
    }

    get hasData() {
        return this.summary.locationCount > 0 || this.summary.productCount > 0;
    }

    get updatedAtLabel() {
        if (this.state.updatedAtLabel) {
            return this.state.updatedAtLabel;
        }
        if (!this.state.updatedAt) {
            return "-";
        }
        const safeValue = this.state.updatedAt.includes(" ") ? this.state.updatedAt.replace(" ", "T") : this.state.updatedAt;
        const parsed = new Date(safeValue);
        if (Number.isNaN(parsed.getTime())) {
            return this.state.updatedAt;
        }
        return parsed.toLocaleString();
    }

    selectWarehouse(warehouseId) {
        this.state.selectedWarehouseId = warehouseId;
        const locations = this.currentWarehouse?.locations || [];
        this.state.selectedLocationId = locations.length ? locations[0].id : null;
        this.initializeLocationTree();
    }

    selectLocation(locationId) {
        this.state.selectedLocationId = locationId;
        this.expandPathToLocation(locationId);
    }

    toggleLocationExpanded(locationId) {
        const nextExpanded = {
            ...this.state.expandedLocationIds,
            [locationId]: !this.state.expandedLocationIds[locationId],
        };
        this.state.expandedLocationIds = nextExpanded;
    }

    initializeLocationTree() {
        const locations = this.currentWarehouse?.locations || [];
        const byId = new Map(locations.map((location) => [location.id, location]));
        const nextExpanded = {};
        for (const location of locations) {
            if (!byId.has(location.parent_id)) {
                nextExpanded[location.id] = true;
            }
        }
        this.state.expandedLocationIds = nextExpanded;
        if (this.state.selectedLocationId) {
            this.expandPathToLocation(this.state.selectedLocationId);
        }
    }

    expandPathToLocation(locationId) {
        const locations = this.currentWarehouse?.locations || [];
        if (!locations.length) {
            return;
        }
        const byId = new Map(locations.map((location) => [location.id, location]));
        if (!byId.has(locationId)) {
            return;
        }
        const nextExpanded = { ...this.state.expandedLocationIds };
        let current = byId.get(locationId);
        while (current) {
            nextExpanded[current.id] = true;
            const parentId = current.parent_id;
            current = byId.get(parentId);
        }
        this.state.expandedLocationIds = nextExpanded;
    }
}

registry.category("actions").add("inventory_3d_dashboard.action", Inventory3DDashboard);
