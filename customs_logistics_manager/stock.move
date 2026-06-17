views/shipment_portal_views.xml:266:        <field name="res_model">shipment.portal.record</field>
views/shipment_portal_views.xml:273:        <field name="res_model">shipment.portal.record</field>
views/shipment_portal_views.xml:281:        <field name="res_model">shipment.portal.record</field>
views/customs_audit_log_views.xml:244:        <field name="res_model">customs.audit.log</field>
views/audit_movement_type_views.xml:62:        <field name="res_model">audit.movement.type</field>
views/logistics_charge_views.xml:74:        <field name="res_model">product.template</field>
views/local_gatepass_views.xml:260:        <field name="res_model">local.gatepass.log</field>
views/gatepass_type_views.xml:56:        <field name="res_model">gatepass.type</field>
models/shipment_portal.py:494:            "res_model": "sale.order",
models/shipment_portal.py:506:            "res_model": "purchase.order",
views/boe_type_views.xml:63:        <field name="res_model">boe.type</field>
models/customs_audit_log.py:483:            "res_model": "shipment.portal.record",
models/customs_audit_log.py:495:            "res_model": "sale.order",
models/customs_audit_log.py:507:            "res_model": "purchase.order",
models/customs_audit_log.py:519:            "res_model": "boe.log",
models/customs_audit_log.py:531:            "res_model": "account.move",
views/boe_log_views.xml:191:        <field name="res_model">boe.log</field>
views/boe_log_views.xml:201:        <field name="res_model">boe.log</field>
views/boe_log_views.xml:213:        <field name="res_model">boe.log</field>
views/intercompany_transfer_views.xml:211:        <field name="res_model">intercompany.transfer</field>
models/local_gatepass_log.py:547:            "res_model": "shipment.portal.record",
models/local_gatepass_log.py:565:            "res_model": "customs.audit.log",
models/local_gatepass_log.py:577:            "res_model": "sale.order",
models/local_gatepass_log.py:589:            "res_model": "purchase.order",
models/account_move_extension.py:264:            "res_model": "shipment.portal.record",
data/logistics_settings_cleanup.xml:7:            search="[('name', '=', 'Automation Settings'), ('res_model', '=', 'res.config.settings')]"/>
data/logistics_settings_cleanup.xml:34:            search="[('res_model', 'in', ['customs.document', 'customs.document.folder', 'customs.document.tag', 'logistics.document.repo'])]"/>
data/logistics_settings_cleanup.xml:43:            search="[('name', '=', 'Intercompany Shipments'), ('res_model', '=', 'intercompany.shipment')]"/>
data/logistics_settings_cleanup.xml:76:            search="[('name', '=', 'Customs Audit Report'), ('res_model', '=', 'customs.audit.report.wizard')]"/>
models/intercompany_transfer.py:489:            "res_model": "stock.picking",
models/intercompany_transfer.py:510:            "res_model": "sale.order",
models/intercompany_transfer.py:523:            "res_model": "purchase.order",
models/boe_log.py:397:            "res_model": "shipment.portal.record",
models/boe_log.py:409:            "res_model": "sale.order",
models/boe_log.py:421:            "res_model": "purchase.order",
models/boe_log.py:433:            "res_model": "account.move",
