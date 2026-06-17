from odoo import api, fields, models


class StockReturnReason(models.Model):
    _name = "stock.return.reason"
    _description = "Stock Return Reason"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    code = fields.Char(required=True, copy=False)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("stock_return_reason_code_uniq", "unique(code)", "The return reason code must be unique."),
    ]

    def _generate_unique_code(self, name, reserved_codes=None):
        slug = self.env["ir.http"]._slugify(name or "", max_length=50).replace("-", "_")
        base_code = slug or "return_reason"
        existing_codes = set(self.search([]).mapped("code")) | set(reserved_codes or [])
        code = base_code
        index = 1
        while code in existing_codes:
            code = f"{base_code}_{index}"
            index += 1
        return code

    @api.model_create_multi
    def create(self, vals_list):
        prepared_vals_list = []
        reserved_codes = set()
        for vals in vals_list:
            vals = dict(vals)
            if not vals.get("code"):
                vals["code"] = self._generate_unique_code(
                    vals.get("name"), reserved_codes=reserved_codes
                )
            reserved_codes.add(vals["code"])
            prepared_vals_list.append(vals)
        return super().create(prepared_vals_list)
