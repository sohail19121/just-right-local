from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class StockLocation(models.Model):
    _inherit = "stock.location"

    is_intercompany_source_location = fields.Boolean(
        string="Default Intercompany Source",
        help="Use this location as the default source location when creating intercompany transfers for this company.",
    )
    is_intercompany_destination_location = fields.Boolean(
        string="Default Intercompany Destination",
        help="Use this location as the default destination location when creating intercompany transfers for this company.",
    )

    @api.constrains(
        "is_intercompany_source_location",
        "is_intercompany_destination_location",
        "usage",
        "company_id",
        "active",
    )
    def _check_intercompany_location_flags(self):
        for location in self:
            if not (location.is_intercompany_source_location or location.is_intercompany_destination_location):
                continue
            if location.usage not in ("internal", "transit"):
                raise ValidationError(_("Intercompany default locations must be internal or transit locations."))
            if not location.company_id:
                raise ValidationError(_("Intercompany default locations must belong to a company."))
            if location.is_intercompany_source_location:
                existing_source = self.search(
                    [
                        ("id", "!=", location.id),
                        ("active", "=", True),
                        ("company_id", "=", location.company_id.id),
                        ("is_intercompany_source_location", "=", True),
                    ],
                    limit=1,
                )
                if existing_source:
                    raise ValidationError(
                        _(
                            "Only one active intercompany source location is allowed per company. "
                            "Remove the flag from %s first."
                        )
                        % existing_source.display_name
                    )
            if location.is_intercompany_destination_location:
                existing_destination = self.search(
                    [
                        ("id", "!=", location.id),
                        ("active", "=", True),
                        ("company_id", "=", location.company_id.id),
                        ("is_intercompany_destination_location", "=", True),
                    ],
                    limit=1,
                )
                if existing_destination:
                    raise ValidationError(
                        _(
                            "Only one active intercompany destination location is allowed per company. "
                            "Remove the flag from %s first."
                        )
                        % existing_destination.display_name
                    )

    @api.model
    def _get_default_intercompany_source_location(self, company):
        if not company:
            return self.browse()
        return self.search(
            [
                ("company_id", "=", company.id),
                ("active", "=", True),
                ("usage", "in", ("internal", "transit")),
                ("is_intercompany_source_location", "=", True),
            ],
            limit=1,
        )

    @api.model
    def _get_default_intercompany_destination_location(self, company):
        if not company:
            return self.browse()
        return self.search(
            [
                ("company_id", "=", company.id),
                ("active", "=", True),
                ("usage", "in", ("internal", "transit")),
                ("is_intercompany_destination_location", "=", True),
            ],
            limit=1,
        )
