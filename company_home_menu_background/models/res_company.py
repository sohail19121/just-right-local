from urllib.parse import quote_plus

from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    home_menu_background_mode = fields.Selection(
        [
            ("none", "Default Odoo Background"),
            ("demo", "Demo Background"),
            ("upload", "Upload Background"),
        ],
        string="Homepage Background Mode",
        default="demo",
        required=True,
    )
    home_menu_background_demo = fields.Selection(
        [
            ("aurora_horizon", "Aurora Horizon"),
            ("sunrise_city", "Sunrise City"),
            ("forest_glow", "Forest Glow"),
            ("desert_dusk", "Desert Dusk"),
        ],
        string="Demo Background",
        default="aurora_horizon",
    )
    home_menu_background_image = fields.Image(
        string="Uploaded Homepage Background",
        attachment=True,
        max_width=4096,
        max_height=4096,
    )

    def _get_home_menu_background_url(self):
        self.ensure_one()
        if self.home_menu_background_mode == "upload" and self.home_menu_background_image:
            unique = fields.Datetime.to_string(self.write_date) if self.write_date else ""
            return (
                "/web/image?model=res.company"
                f"&field=home_menu_background_image&id={self.id}&unique={quote_plus(unique)}"
            )
        if self.home_menu_background_mode == "demo" and self.home_menu_background_demo:
            return (
                "/company_home_menu_background/static/src/img/demo/"
                f"{self.home_menu_background_demo}.png"
            )
        return False

    def get_home_menu_background_data(self):
        self.ensure_one()
        if self.id not in self.env.user.company_ids.ids:
            return {
                "url": False,
                "custom": False,
            }
        url = self.sudo()._get_home_menu_background_url()
        return {
            "url": url or False,
            "custom": bool(url),
        }
