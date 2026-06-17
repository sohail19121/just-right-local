from odoo import api, fields, models

from .logistics_constants import BOE_TYPES, GATEPASS_TYPES, MOVEMENT_TYPES, SHIPMENT_TYPES


class ResCompany(models.Model):
    _inherit = "res.company"

    sale_auto_create_shipment = fields.Boolean(
        string="Auto Create Sale Shipment",
        default=True,
    )
    sale_shipment_type = fields.Selection(
        selection=SHIPMENT_TYPES,
        string="Sale Shipment Type",
        default="export_sea",
    )
    sale_auto_create_audit_log = fields.Boolean(
        string="Auto Create Sale Audit Log",
        default=True,
    )
    sale_audit_movement_type = fields.Selection(
        selection=MOVEMENT_TYPES,
        string="Sale Audit Movement Type Legacy",
        default="jafza_to_export",
    )
    sale_audit_movement_type_id = fields.Many2one(
        "audit.movement.type",
        string="Sale Audit Movement Type",
        domain="[('movement_direction', '=', 'outward'), ('active', '=', True)]",
    )
    sale_auto_create_gatepass = fields.Boolean(
        string="Auto Create Sale Gatepass",
        default=True,
    )
    sale_gatepass_type = fields.Selection(
        selection=GATEPASS_TYPES,
        string="Sale Gatepass Type Legacy",
        default="jafza_to_mainland",
    )
    sale_gatepass_type_id = fields.Many2one(
        "gatepass.type",
        string="Sale Gatepass Type",
        domain="[('movement_direction', '=', 'outward'), ('active', '=', True)]",
    )
    sale_auto_create_boe = fields.Boolean(
        string="Auto Create Sale BOE",
        default=True,
    )
    sale_boe_type = fields.Selection(
        selection=BOE_TYPES,
        string="Sale BOE Type Legacy",
        default="jafza_to_export",
    )
    sale_boe_type_id = fields.Many2one(
        "boe.type",
        string="Sale BOE Type",
        domain="[('boe_direction', '=', 'export'), ('active', '=', True)]",
    )

    purchase_auto_create_shipment = fields.Boolean(
        string="Auto Create Purchase Shipment",
        default=True,
    )
    purchase_shipment_type = fields.Selection(
        selection=SHIPMENT_TYPES,
        string="Purchase Shipment Type",
        default="import_sea",
    )
    purchase_auto_create_audit_log = fields.Boolean(
        string="Auto Create Purchase Audit Log",
        default=True,
    )
    purchase_audit_movement_type = fields.Selection(
        selection=MOVEMENT_TYPES,
        string="Purchase Audit Movement Type Legacy",
        default="import_to_jafza",
    )
    purchase_audit_movement_type_id = fields.Many2one(
        "audit.movement.type",
        string="Purchase Audit Movement Type",
        domain="[('movement_direction', '=', 'inward'), ('active', '=', True)]",
    )
    purchase_auto_create_gatepass = fields.Boolean(
        string="Auto Create Purchase Gatepass",
        default=True,
    )
    purchase_gatepass_type = fields.Selection(
        selection=GATEPASS_TYPES,
        string="Purchase Gatepass Type Legacy",
        default="mainland_to_jafza",
    )
    purchase_gatepass_type_id = fields.Many2one(
        "gatepass.type",
        string="Purchase Gatepass Type",
        domain="[('movement_direction', '=', 'inward'), ('active', '=', True)]",
    )
    purchase_auto_create_boe = fields.Boolean(
        string="Auto Create Purchase BOE",
        default=True,
    )
    purchase_boe_type = fields.Selection(
        selection=BOE_TYPES,
        string="Purchase BOE Type Legacy",
        default="jafza_to_import",
    )
    purchase_boe_type_id = fields.Many2one(
        "boe.type",
        string="Purchase BOE Type",
        domain="[('boe_direction', '=', 'import'), ('active', '=', True)]",
    )

    @api.model_create_multi
    def create(self, vals_list):
        audit_type_model = self.env["audit.movement.type"].sudo()
        boe_type_model = self.env["boe.type"].sudo()
        gatepass_type_model = self.env["gatepass.type"].sudo()
        audit_type_model._ensure_default_types()
        boe_type_model._ensure_default_types()
        gatepass_type_model._ensure_default_types()
        sale_outward = audit_type_model._get_sale_trigger_type()
        purchase_inward = audit_type_model._get_purchase_trigger_type()
        sale_export = boe_type_model._get_default_type("export")
        purchase_import = boe_type_model._get_default_type("import")
        outward_type = gatepass_type_model._get_default_type("outward")
        inward_type = gatepass_type_model._get_default_type("inward")
        for vals in vals_list:
            if sale_outward and not vals.get("sale_audit_movement_type_id"):
                vals["sale_audit_movement_type_id"] = sale_outward.id
            if purchase_inward and not vals.get("purchase_audit_movement_type_id"):
                vals["purchase_audit_movement_type_id"] = purchase_inward.id
            if sale_export and not vals.get("sale_boe_type_id"):
                vals["sale_boe_type_id"] = sale_export.id
            if purchase_import and not vals.get("purchase_boe_type_id"):
                vals["purchase_boe_type_id"] = purchase_import.id
            if outward_type and not vals.get("sale_gatepass_type_id"):
                vals["sale_gatepass_type_id"] = outward_type.id
            if inward_type and not vals.get("purchase_gatepass_type_id"):
                vals["purchase_gatepass_type_id"] = inward_type.id
        return super().create(vals_list)

    def init(self):
        cr = self.env.cr
        audit_type_model = self.env["audit.movement.type"].sudo()
        boe_type_model = self.env["boe.type"].sudo()
        gatepass_type_model = self.env["gatepass.type"].sudo()
        audit_type_model._ensure_default_types()
        boe_type_model._ensure_default_types()
        gatepass_type_model._ensure_default_types()
        sale_outward = audit_type_model._get_sale_trigger_type()
        purchase_inward = audit_type_model._get_purchase_trigger_type()
        sale_export = boe_type_model._get_default_type("export")
        purchase_import = boe_type_model._get_default_type("import")
        outward_type = gatepass_type_model._get_default_type("outward")
        inward_type = gatepass_type_model._get_default_type("inward")
        if sale_outward:
            cr.execute(
                """
                UPDATE res_company
                   SET sale_audit_movement_type_id = %s
                 WHERE sale_audit_movement_type IN %s
                """,
                [sale_outward.id, ("import_to_jafza", "jafza_to_mainland", "jafza_to_export", "jafza_to_mainland")],
            )
            cr.execute(
                """
                UPDATE res_company
                   SET sale_audit_movement_type_id = %s
                 WHERE sale_audit_movement_type_id IS NULL
                """,
                [sale_outward.id],
            )
        if purchase_inward:
            cr.execute(
                """
                UPDATE res_company
                   SET purchase_audit_movement_type_id = %s
                 WHERE purchase_audit_movement_type IN %s
                """,
                [purchase_inward.id, ("import_to_jafza", "mainland_to_jafza", "jafza_to_export", "jafza_to_mainland")],
            )
            cr.execute(
                """
                UPDATE res_company
                   SET purchase_audit_movement_type_id = %s
                 WHERE purchase_audit_movement_type_id IS NULL
                """,
                [purchase_inward.id],
            )
        if sale_export:
            cr.execute(
                """
                UPDATE res_company
                   SET sale_boe_type_id = %s
                 WHERE sale_boe_type_id IS NULL
                   AND sale_boe_type IN %s
                """,
                [sale_export.id, ("jafza_to_export", "jafza_to_import")],
            )
            cr.execute(
                """
                UPDATE res_company
                   SET sale_boe_type_id = %s
                 WHERE sale_boe_type_id IS NULL
                """,
                [sale_export.id],
            )
        if purchase_import:
            cr.execute(
                """
                UPDATE res_company
                   SET purchase_boe_type_id = %s
                 WHERE purchase_boe_type_id IS NULL
                   AND purchase_boe_type IN %s
                """,
                [purchase_import.id, ("jafza_to_export", "jafza_to_import")],
            )
            cr.execute(
                """
                UPDATE res_company
                   SET purchase_boe_type_id = %s
                 WHERE purchase_boe_type_id IS NULL
                """,
                [purchase_import.id],
            )
        if outward_type:
            cr.execute(
                """
                UPDATE res_company
                   SET sale_gatepass_type_id = %s
                 WHERE sale_gatepass_type_id IS NULL
                   AND sale_gatepass_type = %s
                """,
                [outward_type.id, "jafza_to_mainland"],
            )
            cr.execute(
                """
                UPDATE res_company
                   SET sale_gatepass_type_id = %s
                 WHERE sale_gatepass_type_id IS NULL
                """,
                [outward_type.id],
            )
        if inward_type:
            cr.execute(
                """
                UPDATE res_company
                   SET purchase_gatepass_type_id = %s
                 WHERE purchase_gatepass_type_id IS NULL
                   AND purchase_gatepass_type = %s
                """,
                [inward_type.id, "mainland_to_jafza"],
            )
            cr.execute(
                """
                UPDATE res_company
                   SET purchase_gatepass_type_id = %s
                 WHERE purchase_gatepass_type_id IS NULL
                """,
                [inward_type.id],
            )

    def _get_sale_gatepass_type_record(self):
        self.ensure_one()
        gatepass_type_model = self.env["gatepass.type"].sudo()
        if self.sale_gatepass_type_id:
            return self.sale_gatepass_type_id.sudo()
        if self.sale_gatepass_type:
            return gatepass_type_model._get_type_from_legacy_value(self.sale_gatepass_type, "outward")
        return gatepass_type_model._get_default_type("outward")

    def _get_purchase_gatepass_type_record(self):
        self.ensure_one()
        gatepass_type_model = self.env["gatepass.type"].sudo()
        if self.purchase_gatepass_type_id:
            return self.purchase_gatepass_type_id.sudo()
        if self.purchase_gatepass_type:
            return gatepass_type_model._get_type_from_legacy_value(self.purchase_gatepass_type, "inward")
        return gatepass_type_model._get_default_type("inward")

    def _get_sale_audit_movement_type_record(self):
        self.ensure_one()
        audit_type_model = self.env["audit.movement.type"].sudo()
        return audit_type_model._get_sale_trigger_type()

    def _get_purchase_audit_movement_type_record(self):
        self.ensure_one()
        audit_type_model = self.env["audit.movement.type"].sudo()
        return audit_type_model._get_purchase_trigger_type()

    def _get_sale_boe_type_record(self):
        self.ensure_one()
        boe_type_model = self.env["boe.type"].sudo()
        if self.sale_boe_type_id:
            return self.sale_boe_type_id.sudo()
        if self.sale_boe_type:
            return boe_type_model._get_type_from_legacy_value(self.sale_boe_type, "export")
        return boe_type_model._get_default_type("export")

    def _get_purchase_boe_type_record(self):
        self.ensure_one()
        boe_type_model = self.env["boe.type"].sudo()
        if self.purchase_boe_type_id:
            return self.purchase_boe_type_id.sudo()
        if self.purchase_boe_type:
            return boe_type_model._get_type_from_legacy_value(self.purchase_boe_type, "import")
        return boe_type_model._get_default_type("import")
