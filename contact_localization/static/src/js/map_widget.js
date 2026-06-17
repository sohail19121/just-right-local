/** @odoo-module **/

import { registry } from "@web/core/registry";
import { useRef, onMounted, onPatched, Component } from "@odoo/owl";

class MapPreviewWidget extends Component {
    static template = "contact_localization.MapPreviewWidget";

    setup() {
        this.mapRef = useRef("mapContainer");
        this._map = null;
        this._marker = null;

        onMounted(() => this._renderMap());
        onPatched(() => this._renderMap());
    }

    get latitude() {
        return this.props.record.data.partner_latitude || 0;
    }

    get longitude() {
        return this.props.record.data.partner_longitude || 0;
    }

    get hasCoords() {
        return this.latitude !== 0 && this.longitude !== 0;
    }

    _renderMap() {
        if (!this.hasCoords) return;
        const lat = this.latitude;
        const lng = this.longitude;
        const container = this.mapRef.el;
        if (!container) return;

        if (!window.L) {
            this._loadLeaflet().then(() => this._initMap(lat, lng));
        } else {
            this._initMap(lat, lng);
        }
    }

    _loadLeaflet() {
        return new Promise((resolve) => {
            if (document.getElementById("leaflet-css")) {
                if (window.L) { resolve(); return; }
            }
            const link = document.createElement("link");
            link.id = "leaflet-css";
            link.rel = "stylesheet";
            link.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";
            document.head.appendChild(link);

            const script = document.createElement("script");
            script.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
            script.onload = resolve;
            document.head.appendChild(script);
        });
    }

    _initMap(lat, lng) {
        const container = this.mapRef.el;
        if (!container || !window.L) return;

        if (this._map) {
            this._map.setView([lat, lng], 14);
            if (this._marker) this._marker.setLatLng([lat, lng]);
            setTimeout(() => this._map.invalidateSize(), 100);
            return;
        }

        this._map = window.L.map(container).setView([lat, lng], 14);

        window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            attribution: "© OpenStreetMap contributors",
            maxZoom: 19,
        }).addTo(this._map);

        this._marker = window.L.marker([lat, lng]).addTo(this._map);
        setTimeout(() => this._map.invalidateSize(), 300);
    }
}

// ✅ Correct Odoo 17/18/19 registry format
registry.category("fields").add("map_preview", {
    component: MapPreviewWidget,
    displayName: "Map Preview",
    supportedTypes: ["float"],
    extractProps: ({ attrs, field }) => ({}),
});