from odoo import _, api, fields, models


class StockMove(models.Model):
    _inherit = "stock.move"

    picking_display_product_name = fields.Char(
        string="Sale Product Name",
        compute="_compute_picking_display_fields",
    )
    picking_extra_description = fields.Text(
        string="Sale Description",
        compute="_compute_picking_display_fields",
    )
    picking_specification_summary = fields.Char(
        string="Specifications",
        compute="_compute_picking_display_fields",
    )

    @api.depends(
        "sale_line_id",
        "sale_line_id.name",
        "sale_line_id.display_product_name",
        "sale_line_id.product_length",
        "sale_line_id.product_width",
        "sale_line_id.product_thickness",
        "sale_line_id.product_color",
        "sale_line_id.hs_code",
        "sale_line_id.country_of_origin",
        "product_id",
        "product_id.display_name",
        "product_id.display_product_name",
        "product_id.product_length",
        "product_id.product_width",
        "product_id.product_thickness",
        "product_id.product_color",
        "description_picking",
    )
    def _compute_picking_display_fields(self):
        for move in self:
            sale_line = move._get_delivery_report_sale_line()
            if sale_line:
                move.picking_display_product_name = move._get_delivery_report_product_name()
                move.picking_extra_description = move._get_delivery_report_extra_description()
                move.picking_specification_summary = (
                    move._get_delivery_report_specification_summary()
                )
            else:
                move.picking_display_product_name = False
                move.picking_extra_description = False
                move.picking_specification_summary = False

    def _get_delivery_report_sale_line(self):
        self.ensure_one()
        sale_line = self.sale_line_id
        if sale_line and sale_line.product_id == self.product_id:
            return sale_line
        return self.env["sale.order.line"]

    def _get_delivery_report_product_name(self):
        self.ensure_one()
        sale_line = self._get_delivery_report_sale_line()
        candidate_names = (
            sale_line.display_product_name if sale_line else False,
            self.product_id.display_product_name or False,
            self.product_id.display_name or False,
            (sale_line.name.splitlines()[0] if sale_line and sale_line.name else False),
        )
        for candidate in candidate_names:
            if candidate and candidate.strip():
                return candidate.strip()
        if self.description_picking:
            return self.description_picking.splitlines()[0].strip()
        return ""

    def _get_delivery_report_extra_description(self, description=None):
        self.ensure_one()
        description = description if description is not None else self.description_picking or ""
        if not description:
            return ""

        sale_line = self._get_delivery_report_sale_line()
        name_lines = description.splitlines()
        first_line = name_lines[0].strip() if name_lines else ""
        remaining_lines = "\n".join(name_lines[1:]).strip()
        candidate_names = {
            candidate
            for candidate in (
                self._get_delivery_report_product_name(),
                (self.product_id.display_name or "").strip(),
                (self.product_id.name or "").strip(),
                (
                    sale_line.name.splitlines()[0].strip()
                    if sale_line and sale_line.name
                    else False
                ),
            )
            if candidate
        }
        if first_line in candidate_names:
            return remaining_lines
        if candidate_names:
            return description.strip()
        return remaining_lines

    def _get_delivery_report_specification_summary(self):
        self.ensure_one()
        sale_line = self._get_delivery_report_sale_line()
        source = sale_line or self.product_id
        parts = []
        if source.product_length:
            parts.append(_("L: %s") % f"{source.product_length:.3f}")
        if source.product_width:
            parts.append(_("W: %s") % f"{source.product_width:.3f}")
        if source.product_thickness:
            parts.append(_("T: %s") % f"{source.product_thickness:.3f}")
        if "product_color" in source._fields and source.product_color:
            parts.append(_("Color: %s") % source.product_color)
        if "hs_code" in source._fields and source.hs_code:
            parts.append(_("HS: %s") % source.hs_code)
        if "country_of_origin" in source._fields and source.country_of_origin:
            parts.append(_("COO: %s") % source.country_of_origin.display_name)
        return " | ".join(parts)


class StockMoveLine(models.Model):
    _inherit = "stock.move.line"

    def _get_delivery_report_product_name(self):
        self.ensure_one()
        return self.move_id._get_delivery_report_product_name()

    def _get_delivery_report_extra_description(self, description=None):
        self.ensure_one()
        return self.move_id._get_delivery_report_extra_description(description=description)

    def _get_delivery_report_specification_summary(self):
        self.ensure_one()
        return self.move_id._get_delivery_report_specification_summary()

    def _get_aggregated_properties(self, move_line=False, move=False):
        properties = super()._get_aggregated_properties(move_line=move_line, move=move)
        current_move = move or move_line.move_id
        product_name = current_move._get_delivery_report_product_name()
        description = current_move._get_delivery_report_extra_description()
        specification_summary = current_move._get_delivery_report_specification_summary()

        properties["name"] = product_name
        properties["description"] = description
        properties["delivery_specification_summary"] = specification_summary
        properties["line_key"] = "_".join(
            str(part)
            for part in (
                properties["line_key"],
                product_name or "",
                description or "",
                specification_summary or "",
            )
        )
        return properties
