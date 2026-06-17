from odoo import _, api, fields, models

from .logistics_constants import GATEPASS_MOVEMENT_DIRECTIONS, LEGACY_GATEPASS_TYPE_DIRECTIONS


class GatepassType(models.Model):
    _name = "gatepass.type"
    _description = "Gatepass Type"
    _order = "sequence, name, id"

    name = fields.Char(string="Name", required=True)
    movement_direction = fields.Selection(
        selection=GATEPASS_MOVEMENT_DIRECTIONS,
        string="Movement Direction",
        required=True,
        default="outward",
        index=True,
    )
    sequence = fields.Integer(string="Sequence", default=10)
    active = fields.Boolean(default=True)

    def name_get(self):
        directions = dict(GATEPASS_MOVEMENT_DIRECTIONS)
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
                "name": _("JAFZA to Mainland"),
                "movement_direction": "outward",
                "sequence": 10,
            },
            {
                "name": _("Mainland to JAFZA"),
                "movement_direction": "inward",
                "sequence": 20,
            },
        ]
        for vals in defaults:
            if not self.search([("movement_direction", "=", vals["movement_direction"])], limit=1):
                self.create(vals)
        return True

    @api.model
    def _get_default_type(self, movement_direction):
        self._ensure_default_types()
        gatepass_type = self.search(
            [("movement_direction", "=", movement_direction), ("active", "=", True)],
            order="sequence, id",
            limit=1,
        )
        if gatepass_type:
            return gatepass_type
        return self.with_context(active_test=False).search(
            [("movement_direction", "=", movement_direction)],
            order="sequence, id",
            limit=1,
        )

    @api.model
    def _get_type_from_legacy_value(self, legacy_value, default_direction="outward"):
        direction = LEGACY_GATEPASS_TYPE_DIRECTIONS.get(legacy_value, default_direction)
        return self._get_default_type(direction)
