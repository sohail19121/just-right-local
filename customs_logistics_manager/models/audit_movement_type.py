from odoo import _, api, fields, models

from .logistics_constants import AUDIT_MOVEMENT_DIRECTIONS, LEGACY_AUDIT_MOVEMENT_TYPE_DIRECTIONS


class AuditMovementType(models.Model):
    _name = "audit.movement.type"
    _description = "Audit Movement Type"
    _order = "sequence, name, id"

    name = fields.Char(string="Name", required=True)
    legacy_code = fields.Char(string="Legacy Code", index=True, copy=False)
    movement_direction = fields.Selection(
        selection=AUDIT_MOVEMENT_DIRECTIONS,
        string="Movement Direction",
        required=True,
        default="outward",
        index=True,
    )
    sequence = fields.Integer(string="Sequence", default=10)
    active = fields.Boolean(default=True)

    _legacy_code_uniq = models.Constraint(
        "unique(legacy_code)",
        "The legacy code must be unique.",
    )

    def name_get(self):
        directions = dict(AUDIT_MOVEMENT_DIRECTIONS)
        return [
            (
                record.id,
                "%s (%s)" % (record.name, directions.get(record.movement_direction, record.movement_direction)),
            )
            for record in self
        ]

    @api.model
    def _ensure_default_types(self):
        defaults = [
            {
                "name": _("Import to JAFZA"),
                "legacy_code": "import_to_jafza",
                "movement_direction": "inward",
                "sequence": 10,
            },
            {
                "name": _("Mainland to JAFZA"),
                "legacy_code": "mainland_to_jafza",
                "movement_direction": "inward",
                "sequence": 20,
            },
            {
                "name": _("JAFZA to Mainland"),
                "legacy_code": "jafza_to_mainland",
                "movement_direction": "outward",
                "sequence": 30,
            },
            {
                "name": _("JAFZA to Export"),
                "legacy_code": "jafza_to_export",
                "movement_direction": "outward",
                "sequence": 40,
            },
        ]
        for vals in defaults:
            existing = self.with_context(active_test=False).search([("legacy_code", "=", vals["legacy_code"])], limit=1)
            if not existing:
                self.create(vals)
                continue
            updates = {}
            for field_name in ("name", "movement_direction", "sequence"):
                if existing[field_name] != vals[field_name]:
                    updates[field_name] = vals[field_name]
            if updates:
                existing.write(updates)
        return True

    @api.model
    def _get_default_type(self, movement_direction):
        self._ensure_default_types()
        movement_type = self.search(
            [("movement_direction", "=", movement_direction), ("active", "=", True)],
            order="sequence, id",
            limit=1,
        )
        if movement_type:
            return movement_type
        return self.with_context(active_test=False).search(
            [("movement_direction", "=", movement_direction)],
            order="sequence, id",
            limit=1,
        )

    @api.model
    def _get_type_by_legacy_code(self, legacy_code, default_direction="outward"):
        self._ensure_default_types()
        if legacy_code:
            movement_type = self.with_context(active_test=False).search(
                [("legacy_code", "=", legacy_code)],
                limit=1,
            )
            if movement_type:
                return movement_type
        direction = LEGACY_AUDIT_MOVEMENT_TYPE_DIRECTIONS.get(legacy_code, default_direction)
        return self._get_default_type(direction)

    @api.model
    def _get_type_from_legacy_value(self, legacy_value, default_direction="outward"):
        movement_type = self._get_type_by_legacy_code(legacy_value, default_direction)
        if movement_type:
            return movement_type
        direction = LEGACY_AUDIT_MOVEMENT_TYPE_DIRECTIONS.get(legacy_value, default_direction)
        return self._get_default_type(direction)

    @api.model
    def _get_sale_trigger_type(self):
        return self._get_type_by_legacy_code("jafza_to_export", "outward")

    @api.model
    def _get_purchase_trigger_type(self):
        return self._get_type_by_legacy_code("import_to_jafza", "inward")
