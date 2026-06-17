from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    display_product_name = fields.Char(
        string="Display Product Name",
        compute="_compute_display_product_name",
        inverse="_set_display_product_name",
        store=True,
    )
    product_length = fields.Float(
        string="Length",
        digits=(16, 3),
        compute="_compute_product_length",
        inverse="_set_product_length",
        store=True,
    )
    product_width = fields.Float(
        string="Width",
        digits=(16, 3),
        compute="_compute_product_width",
        inverse="_set_product_width",
        store=True,
    )
    product_thickness = fields.Float(
        string="Thickness",
        digits=(16, 3),
        compute="_compute_product_thickness",
        inverse="_set_product_thickness",
        store=True,
    )
    product_color = fields.Char(
        string="Color",
        compute="_compute_product_color",
        inverse="_set_product_color",
        store=True,
    )

    @api.depends("product_variant_ids.display_product_name")
    def _compute_display_product_name(self):
        self._compute_template_field_from_variant_field("display_product_name")

    def _set_display_product_name(self):
        self._set_product_variant_field("display_product_name")

    @api.depends("product_variant_ids.product_length")
    def _compute_product_length(self):
        self._compute_template_field_from_variant_field("product_length")

    def _set_product_length(self):
        self._set_product_variant_field("product_length")

    @api.depends("product_variant_ids.product_width")
    def _compute_product_width(self):
        self._compute_template_field_from_variant_field("product_width")

    def _set_product_width(self):
        self._set_product_variant_field("product_width")

    @api.depends("product_variant_ids.product_thickness")
    def _compute_product_thickness(self):
        self._compute_template_field_from_variant_field("product_thickness")

    def _set_product_thickness(self):
        self._set_product_variant_field("product_thickness")

    @api.depends("product_variant_ids.product_color")
    def _compute_product_color(self):
        self._compute_template_field_from_variant_field("product_color")

    def _set_product_color(self):
        self._set_product_variant_field("product_color")
