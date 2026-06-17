from odoo import _, api, fields, models

from .logistics_constants import BOE_DIRECTIONS, LEGACY_BOE_TYPE_DIRECTIONS


class BoeType(models.Model):
    _name = "boe.type"
    _description = "BOE Type"
    _order = "sequence, name, id"

    name = fields.Char(string="Name", required=True)
    legacy_code = fields.Char(string="Legacy Code", index=True, copy=False)
    boe_direction = fields.Selection(
        selection=BOE_DIRECTIONS,
        string="BOE Direction",
        required=True,
        default="export",
        index=True,
    )
    sequence = fields.Integer(string="Sequence", default=10)
    active = fields.Boolean(default=True)

    _legacy_code_uniq = models.Constraint(
        "unique(legacy_code)",
        "The legacy code must be unique.",
    )

    def name_get(self):
        directions = dict(BOE_DIRECTIONS)
        return [
            (
                record.id,
                "%s (%s)" % (record.name, directions.get(record.boe_direction, record.boe_direction)),
            )
            for record in self
        ]

    @api.model
    def _ensure_default_types(self):
        defaults = [
            {
                "name": _("JAFZA to Export"),
                "legacy_code": "jafza_to_export",
                "boe_direction": "export",
                "sequence": 10,
            },
            {
                "name": _("JAFZA Import"),
                "legacy_code": "jafza_to_import",
                "boe_direction": "import",
                "sequence": 20,
            },
        ]
        for vals in defaults:
            if not self.with_context(active_test=False).search([("legacy_code", "=", vals["legacy_code"])], limit=1):
                self.create(vals)
        return True

    @api.model
    def _get_default_type(self, boe_direction):
        self._ensure_default_types()
        boe_type = self.search(
            [("boe_direction", "=", boe_direction), ("active", "=", True)],
            order="sequence, id",
            limit=1,
        )
        if boe_type:
            return boe_type
        return self.with_context(active_test=False).search(
            [("boe_direction", "=", boe_direction)],
            order="sequence, id",
            limit=1,
        )

    @api.model
    def _get_type_from_legacy_value(self, legacy_value, default_direction="export"):
        self._ensure_default_types()
        if legacy_value:
            boe_type = self.with_context(active_test=False).search(
                [("legacy_code", "=", legacy_value)],
                limit=1,
            )
            if boe_type:
                return boe_type
        direction = LEGACY_BOE_TYPE_DIRECTIONS.get(legacy_value, default_direction)
        return self._get_default_type(direction)
