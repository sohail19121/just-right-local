import base64
import io

import xlsxwriter

from odoo import _, api, fields, models


SPECIFICATION_FIELDS = (
    "display_product_name",
    "product_length",
    "product_width",
    "product_thickness",
    "product_color",
    "hs_code",
    "country_of_origin",
)

class AccountMove(models.Model):
    _inherit = 'account.move'

    invoice_bank_account_ids = fields.Many2many(
        comodel_name='company.bank.account',
        relation='account_move_company_bank_account_rel',
        column1='move_id',
        column2='bank_account_id',
        string='Bank Accounts to Print',
        compute='_compute_invoice_bank_account_ids',
        store=True,
        readonly=False,
        precompute=True,
        domain="[('company_id', '=', company_id)]",
        help="Bank account(s) printed on the invoice PDF. Automatically "
             "pre-filled with the company accounts that match the invoice "
             "currency. You can add or remove accounts manually.",
    )

    @api.depends('currency_id', 'company_id', 'move_type')
    def _compute_invoice_bank_account_ids(self):
        BankAccount = self.env['company.bank.account']
        for move in self:
            # Only relevant for customer invoices / credit notes.
            if move.is_sale_document(include_receipts=True) and move.currency_id:
                move.invoice_bank_account_ids = BankAccount.search([
                    ('company_id', '=', move.company_id.id),
                    ('currency_id', '=', move.currency_id.id),
                ])
            else:
                move.invoice_bank_account_ids = [fields.Command.clear()]

    def _get_invoice_report_source_orders(self):
        """Return the sale order(s) this invoice originates from, if any."""
        self.ensure_one()
        if "sale_line_ids" not in self.env["account.move.line"]._fields:
            return self.env["sale.order"].browse()
        return self.invoice_line_ids.sale_line_ids.order_id

    def _get_invoice_report_incoterm_code(self):
        self.ensure_one()
        if self.invoice_incoterm_id:
            return self.invoice_incoterm_id.code or self.invoice_incoterm_id.display_name or ""
        source_orders = self._get_invoice_report_source_orders()
        if source_orders:
            return source_orders[0]._get_sale_report_incoterm_code()
        return ""

    def _get_invoice_report_incoterm_location(self):
        self.ensure_one()
        if self.incoterm_location:
            return self.incoterm_location
        source_orders = self._get_invoice_report_source_orders()
        if source_orders:
            return source_orders[0]._get_sale_report_incoterm_location()
        return ""

    def _get_invoice_report_shipment_details(self):
        """Build the shipment/incoterm detail lines shown on the invoice PDF.

        Mirrors the structure produced by
        ``sale.order._get_sale_report_shipment_details`` so the invoice presents
        the same logistics information as the originating sale order.

        The standard invoice report already renders the Incoterm (and its
        location) whenever ``invoice_incoterm_id`` is set, so those entries are
        only added here when the move itself has no incoterm, to avoid printing
        the same information twice.
        """
        self.ensure_one()
        details = []
        source_orders = self._get_invoice_report_source_orders()
        loading_place = ""
        discharge_place = ""
        if source_orders:
            order = source_orders[0]
            loading_place = order._get_sale_report_loading_place_display()
            discharge_place = order._get_sale_report_discharge_place_display()

        if loading_place:
            details.append({"label": _("Place of Loading"), "value": loading_place})
        if discharge_place:
            details.append({"label": _("Place of Discharge"), "value": discharge_place})

        # Avoid duplicating the Incoterm already shown by the standard report.
        if not self.invoice_incoterm_id:
            incoterm_code = self._get_invoice_report_incoterm_code()
            incoterm_location = self._get_invoice_report_incoterm_location()
            if incoterm_code:
                details.append({"label": _("Incoterm"), "value": incoterm_code})
            if incoterm_location:
                details.append({"label": _("Incoterm Location"), "value": incoterm_location})
        return details


    # ─────────────────────────────────────────────────────────────────────────────
#  Odoo Invoice → Enhanced Excel Export
#  Drop this method into your account.move model (or a wizard/report model).
#  Requires: xlsxwriter  (pip install XlsxWriter)
#  Usage:    call action_export_invoice_xlsx() from a button on account.move
# ─────────────────────────────────────────────────────────────────────────────

    # ── Public action ────────────────────────────────────────────────────────
    def action_export_invoice_xlsx(self):
        self.ensure_one()
        buf = io.BytesIO()
        wb = xlsxwriter.Workbook(buf, {"in_memory": True})
        self._build_invoice_workbook(wb)
        wb.close()
        buf.seek(0)
        data = base64.b64encode(buf.read())
        buf.close()

        fname = "Invoice_%s.xlsx" % (self.name or "Draft").replace("/", "_")
        att = self.env["ir.attachment"].create({
            "name": fname,
            "type": "binary",
            "datas": data,
            "res_model": self._name,
            "res_id": self.id,
            "mimetype": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        })
        return {
            "type": "ir.actions.act_url",
            "url": "/web/content/%s?download=true" % att.id,
            "target": "self",
        }



  # ─────────────────────────────────────────────────────────────────────────────
#  invoice_workbook.py  —  Premium Odoo TAX INVOICE builder
#
#  Drop this method inside your account.move model class.
#
#  Fixes in this version:
#    • 1 bank  → full-width card (cols 0-8)
#    • 2 banks → side-by-side  (0-3 | 5-8, white gap col 4)
#    • 3-4     → two rows of side-by-side cards
#    • 5+      → auto-stacks: pairs of rows, no empty space
#    • Bank label font  bigger (9pt bold) + proper contrast
#    • Product specs    row height auto via wrap=True + taller default row
#    • Description col  wider, specs col wider
#    • Col A width 16   so bank labels never clip
# ─────────────────────────────────────────────────────────────────────────────

    def _build_invoice_workbook(self, wb):
        self.ensure_one()
        company       = self.company_id
        currency_name = self.currency_id.name or ""

        # ── Palette ───────────────────────────────────────────────────────────────
        BLACK      = "#111111"
        DARK       = "#1F2937"
        AMBER      = "#F5A800"
        AMBER2     = "#FFBE2E"
        AMBER_LITE = "#FFF8E1"
        AMBER_MID  = "#FFF0C0"
        WHITE      = "#FFFFFF"
        GRAY_LIGHT = "#F9FAFB"
        GRAY_MED   = "#E5E7EB"
        MUTED      = "#6B7280"
        ACCENT     = "#374151"
        RED_BG     = "#FEE2E2"
        RED_FG     = "#991B1B"
        GREEN_BG   = "#DCFCE7"
        GREEN_FG   = "#166534"
        BLUE       = "#1E40AF"
        STRIPE_A   = "#FAFAFA"
        STRIPE_B   = "#FFFFFF"

        NF  = '#,##0.00'
        NF0 = '#,##0'

        # ── Format factory ────────────────────────────────────────────────────────
        def fmt(bold=False, size=9, color="#1A1A1A", bg=None, align="left",
                valign="vcenter", wrap=False, italic=False, num_fmt=None,
                indent=0, font="Calibri",
                top=0, bottom=0, left=0, right=0,
                top_color=None, bottom_color=None):
            d = dict(bold=bold, font_size=size, font_color=color,
                     align=align, valign=valign, text_wrap=wrap,
                     italic=italic, font_name=font, indent=indent)
            if bg:      d["bg_color"]   = bg
            if num_fmt: d["num_format"] = num_fmt
            if top:
                d["top"] = top
                if top_color: d["top_color"] = top_color
            if bottom:
                d["bottom"] = bottom
                if bottom_color: d["bottom_color"] = bottom_color
            if left:  d["left"]  = left
            if right: d["right"] = right
            return wb.add_format(d)

        # ── All formats ───────────────────────────────────────────────────────────

        # Header band
        f_co_name    = fmt(bold=True, size=22, color=AMBER,     bg=BLACK, align="left",  indent=1)
        f_co_sub     = fmt(           size=9,  color="#BBBBBB", bg=BLACK, align="left",  indent=1)
        f_co_addr    = fmt(           size=9,  color="#CCCCCC", bg=BLACK, align="right")
        f_co_meta    = fmt(           size=8,  color="#888888", bg=BLACK, align="left",  indent=1)
        f_co_meta_r  = fmt(           size=8,  color="#888888", bg=BLACK, align="right")
        f_black_pad  = fmt(bg=BLACK)
        f_amber_str  = fmt(bg=AMBER)
        f_amber2_str = fmt(bg=AMBER2)

        # Banner
        f_tax_lbl    = fmt(bold=True, size=18, color=BLACK, bg=AMBER, align="left",  valign="vcenter", indent=2)
        f_tax_num    = fmt(bold=True, size=14, color=BLACK, bg=AMBER, align="right", valign="vcenter")

        # Section headers
        f_sec_hdr    = fmt(bold=True, size=9,  color=WHITE, bg=DARK,  align="left", valign="vcenter", indent=2)
        f_sec_amber  = fmt(bold=True, size=11, color=BLACK, bg=AMBER, align="left", valign="vcenter", indent=2)

        # Bill To
        f_bill_co    = fmt(bold=True, size=11, color=BLACK,  bg=GRAY_LIGHT, align="left", indent=2)
        f_bill_a     = fmt(           size=9,  color=ACCENT, bg=STRIPE_A,   align="left", indent=2)
        f_bill_b     = fmt(           size=9,  color=ACCENT, bg=STRIPE_B,   align="left", indent=2)
        f_bill_gstin = fmt(bold=True, size=8,  color=MUTED,  bg=GRAY_LIGHT, align="left", indent=2)

        # Invoice Details
        f_inv_lbl    = fmt(bold=True, size=8, color=MUTED,  bg=STRIPE_A,  align="left", indent=2)
        f_inv_lbl2   = fmt(bold=True, size=8, color=MUTED,  bg=STRIPE_B,  align="left", indent=2)
        f_inv_val    = fmt(           size=9, color=DARK,   bg=STRIPE_A,  align="left", indent=1)
        f_inv_val2   = fmt(           size=9, color=DARK,   bg=STRIPE_B,  align="left", indent=1)
        f_inv_amber  = fmt(bold=True, size=9, color=BLACK,  bg=AMBER_MID, align="left", indent=1)
        f_status_ok  = fmt(bold=True, size=8, color=GREEN_FG, bg=GREEN_BG, align="center")
        f_status_red = fmt(bold=True, size=8, color=RED_FG,   bg=RED_BG,   align="center")

        # ── Bank card formats ─────────────────────────────────────────────────────
        # Currency pill
        f_card_ccy   = fmt(bold=True, size=12, color=BLACK, bg=AMBER,    align="center", valign="vcenter")
        # Bank name header
        f_card_hdr   = fmt(bold=True, size=10, color=WHITE, bg=BLACK,    align="left",   valign="vcenter", indent=2)
        # Labels — NOW 9pt bold so they are clearly readable
        f_card_lbl   = fmt(bold=True, size=9,  color=ACCENT, bg=STRIPE_A, align="left",  indent=1)
        f_card_lbl2  = fmt(bold=True, size=9,  color=ACCENT, bg=STRIPE_B, align="left",  indent=1)
        # Plain values
        f_card_val   = fmt(           size=9,  color=DARK,  bg=STRIPE_A, align="left",   indent=1)
        f_card_val2  = fmt(           size=9,  color=DARK,  bg=STRIPE_B, align="left",   indent=1)
        # Code values (account no, IBAN) — Courier
        f_card_key   = fmt(           size=9,  color=DARK,  bg=STRIPE_A, align="left",   indent=1, font="Courier New")
        f_card_key2  = fmt(           size=9,  color=DARK,  bg=STRIPE_B, align="left",   indent=1, font="Courier New")
        # SWIFT — bold blue Courier so it stands out instantly
        f_card_swift = fmt(bold=True, size=9,  color=BLUE,  bg=STRIPE_A, align="left",   indent=1, font="Courier New")
        f_card_swift2= fmt(bold=True, size=9,  color=BLUE,  bg=STRIPE_B, align="left",   indent=1, font="Courier New")
        f_amber_ln   = fmt(bg=AMBER2)

        # Table header
        f_th         = fmt(bold=True, size=9, color=WHITE, bg=BLACK, align="center", valign="vcenter")
        f_th_l       = fmt(bold=True, size=9, color=WHITE, bg=BLACK, align="left",   valign="vcenter", indent=2)
        f_th_r       = fmt(bold=True, size=9, color=WHITE, bg=BLACK, align="right",  valign="vcenter")

        # Table rows — alternating
        f_td_num     = fmt(           size=9,  color=MUTED,  bg=STRIPE_B, align="center", valign="vcenter")
        f_td_num_a   = fmt(           size=9,  color=MUTED,  bg=STRIPE_A, align="center", valign="vcenter")
        f_td         = fmt(bold=True, size=9,  color=BLACK,  bg=STRIPE_B, align="left",   valign="top",    indent=2)
        f_td_a       = fmt(bold=True, size=9,  color=BLACK,  bg=STRIPE_A, align="left",   valign="top",    indent=2)
        # Specs — wrap=True + valign top so text auto-expands row
        f_td_spec    = fmt(italic=True, size=8, color=MUTED, bg=STRIPE_B, align="left",   valign="top",    indent=2, wrap=True)
        f_td_spec_a  = fmt(italic=True, size=8, color=MUTED, bg=STRIPE_A, align="left",   valign="top",    indent=2, wrap=True)
        f_td_c       = fmt(           size=9,  color=BLACK,  bg=STRIPE_B, align="center", valign="vcenter")
        f_td_c_a     = fmt(           size=9,  color=BLACK,  bg=STRIPE_A, align="center", valign="vcenter")
        f_td_r       = fmt(           size=9,  color=BLACK,  bg=STRIPE_B, align="right",  valign="vcenter", num_fmt=NF)
        f_td_r_a     = fmt(           size=9,  color=BLACK,  bg=STRIPE_A, align="right",  valign="vcenter", num_fmt=NF)
        f_td_disc    = fmt(           size=9,  color=MUTED,  bg=STRIPE_B, align="center", valign="vcenter", num_fmt='0.0"%"')
        f_td_disc_a  = fmt(           size=9,  color=MUTED,  bg=STRIPE_A, align="center", valign="vcenter", num_fmt='0.0"%"')
        f_td_tax     = fmt(           size=8,  color=ACCENT, bg=STRIPE_B, align="center", valign="vcenter")
        f_td_tax_a   = fmt(           size=8,  color=ACCENT, bg=STRIPE_A, align="center", valign="vcenter")
        f_td_sub     = fmt(bold=True, size=9,  color=BLACK,  bg=STRIPE_B, align="right",  valign="vcenter", num_fmt=NF)
        f_td_sub_a   = fmt(bold=True, size=9,  color=BLACK,  bg=STRIPE_A, align="right",  valign="vcenter", num_fmt=NF)

        # Totals
        f_tot_lbl    = fmt(           size=10, color=ACCENT, bg=AMBER_LITE, align="right", indent=2)
        f_tot_val    = fmt(bold=True, size=10, color=BLACK,  bg=AMBER_LITE, align="right", num_fmt=NF)
        f_grand_lbl  = fmt(bold=True, size=12, color=WHITE,  bg=BLACK,      align="right", indent=2)
        f_grand_val  = fmt(bold=True, size=13, color=BLACK,  bg=AMBER,      align="right", num_fmt=NF)

        # Notes
        f_notes_hdr  = fmt(bold=True, size=9, color=WHITE,  bg=DARK,       align="left", indent=2)
        f_note_num   = fmt(bold=True, size=9, color=AMBER,  bg=GRAY_LIGHT, align="center")
        f_note       = fmt(           size=9, color=ACCENT, bg=GRAY_LIGHT, align="left", indent=2)
        f_note2      = fmt(           size=9, color=ACCENT, bg=WHITE,      align="left", indent=2)

        # Signature
        f_sig_hdr    = fmt(bold=True,  size=9, color=WHITE, bg=BLACK,      align="left",  indent=2)
        f_sig_body   = fmt(bg=AMBER_LITE)
        f_sig_lbl    = fmt(italic=True,size=8, color=MUTED, bg=AMBER_LITE, align="left",  indent=2)
        f_sig_lbl_r  = fmt(italic=True,size=8, color=MUTED, bg=AMBER_LITE, align="right")

        # Footer
        f_ftr_stripe = fmt(bg=AMBER)
        f_ftr_l      = fmt(italic=True,size=8, color="#AAAAAA", bg=BLACK, align="left",  indent=2)
        f_ftr_r      = fmt(bold=True,  size=8, color=AMBER,     bg=BLACK, align="right")

        # Misc
        f_white      = wb.add_format({"bg_color": WHITE})
        f_gray_sep   = wb.add_format({"bg_color": GRAY_MED})

        # ── Worksheet setup ───────────────────────────────────────────────────────
        ws = wb.add_worksheet("Invoice")
        ws.hide_gridlines(2)
        ws.set_landscape()
        ws.set_paper(9)
        ws.fit_to_pages(1, 0)
        ws.set_margins(0.35, 0.35, 0.40, 0.40)
        ws.repeat_rows(0, 7)

        # ── Column widths ─────────────────────────────────────────────────────────
        #
        #  Col   A(0)  B(1)  C(2)  D(3)  E(4)  F(5)  G(6)  H(7)  I(8)
        #  Width   16    16    14    20     8    12     8    14    14
        #
        #  Col A = 16  →  "ACCOUNT HOLDER", "SWIFT / BIC" etc. never clip.
        #  In the bank card:
        #    Full-width card  (1 bank)  → label=A, value=B..I
        #    Left card        (2+ banks)→ label=A, value=B..D
        #    Right card       (2+ banks)→ label=F, value=G..I  (F=12, same feel)
        #
        col_w = [16, 16, 14, 20, 8, 12, 8, 14, 14]
        for i, w in enumerate(col_w):
            ws.set_column(i, i, w)
        LC = 8

        # ── Helpers ───────────────────────────────────────────────────────────────
        def rh(row, h): ws.set_row(row, h)

        def mw(row, c1, c2, val, f_):
            if c1 == c2: ws.write(row, c1, val, f_)
            else:        ws.merge_range(row, c1, row, c2, val, f_)

        def fill(row, f_):
            for c in range(9): ws.write(row, c, None, f_)

        def fill_r(row, c1, c2, f_):
            for c in range(c1, c2 + 1): ws.write(row, c, None, f_)

        # ── RENDER ────────────────────────────────────────────────────────────────

        # ROW 0-1: black top margin
        rh(0, 5);  fill(0, f_black_pad)
        rh(1, 6);  fill(1, f_black_pad)

        # ROW 2: company name + street
        rh(2, 36); fill(2, f_black_pad)
        mw(2, 0, 5, "  " + (company.name or ""),    f_co_name)
        mw(2, 6, LC, (company.street or "") + "  ", f_co_addr)

        # ROW 3: tagline + city/country
        rh(3, 16); fill(3, f_black_pad)
        tagline = getattr(company, "tagline", None) or "Excellence in Manufacturing & Export"
        mw(3, 0, 5, "  " + tagline, f_co_sub)
        mw(3, 6, LC,
           (company.city or "") + ", " + (company.country_id.name or "") + "  ",
           f_co_addr)

        # ROW 4: GST / CIN / phone / email
        rh(4, 14); fill(4, f_black_pad)
        vat = company.vat or ""
        mw(4, 0, 4,
           "  TRN: %s   |   CIN: %s" % (vat, company.company_registry or ""),
           f_co_meta)
        mw(4, 5, LC,
           "\u260e %s   |   \u2709 %s  " % (company.phone or "", company.email or ""),
           f_co_meta_r)

        # ROW 5: amber stripe
        rh(5, 7);  fill(5, f_amber_str)

        # ROW 6: white spacer
        rh(6, 5);  fill(6, f_white)

        # ROW 7: TAX INVOICE / CREDIT NOTE banner
        rh(7, 34)
        doc_label = "TAX INVOICE" if self.move_type == "out_invoice" else "CREDIT NOTE"
        mw(7, 0, 4, "   \u2756  " + doc_label,       f_tax_lbl)
        mw(7, 5, LC, (self.name or "Draft") + "  ",   f_tax_num)

        # ROW 8: thin amber sub-stripe
        rh(8, 4); fill(8, f_amber2_str)

        # ROW 9: gap
        rh(9, 7); fill(9, f_white)

        # ROW 10: BILL TO / INVOICE DETAILS headers
        rh(10, 20)
        mw(10, 0, 4, "   \u25aa  BILL TO",          f_sec_hdr)
        mw(10, 5, LC, "   \u25aa  INVOICE DETAILS", f_sec_hdr)

        # ROWS 11-17: Bill To + Invoice Details
        partner    = self.partner_id
        bill_lines = [
            (partner.commercial_company_name or partner.name or "", "co"),
            (partner.name if partner.commercial_company_name else "", "a"),
            (partner.street or "",                                    "b"),
            ("%s %s, %s" % (partner.city or "", partner.zip or "",
                             partner.country_id.name or ""),          "a"),
            ("GSTIN: " + (partner.vat or ""),                        "gstin"),
            (partner.email or "",                                     "b"),
            (partner.phone or partner.mobile or "",                   "a"),
        ]
        bill_fmt = {
            "co":    f_bill_co,
            "a":     f_bill_a,
            "b":     f_bill_b,
            "gstin": f_bill_gstin,
        }
        inv_details = [
            ("Invoice Date", self.invoice_date.strftime("%d %b %Y")
                             if self.invoice_date else "",      False),
            ("Due Date",     self.invoice_date_due.strftime("%d %b %Y")
                             if self.invoice_date_due else "",  False),
            ("P.O. Number",  self.invoice_origin or "",         False),
            ("Currency",     currency_name,                     "amber"),
            ("Terms",        self.invoice_payment_term_id.name or "Net 30 Days", False),
            ("Status",       dict(self._fields["state"].selection).get(self.state, ""),
                             "status"),
        ]

        for i, (val, style) in enumerate(bill_lines):
            rn = 11 + i
            rh(rn, 17)
            mw(rn, 0, 4, "  " + val, bill_fmt[style])

        for i, (lbl, val, flag) in enumerate(inv_details):
            rn    = 11 + i
            lbl_f = f_inv_lbl if i % 2 == 0 else f_inv_lbl2
            if flag == "status":
                val_f = f_status_ok  if val.lower() in ("posted", "paid") else f_status_red
                val   = "  \u25cf " + val
            elif flag == "amber":
                val_f = f_inv_amber
            else:
                val_f = f_inv_val if i % 2 == 0 else f_inv_val2
            ws.write(rn, 5, "  " + lbl, lbl_f)
            mw(rn, 6, LC, "  " + val, val_f)

        # gap + thin gold line
        rh(17, 6);  fill(17, f_white)
        rh(18, 4);  fill(18, f_amber_str)

        # ── LOGISTICS / SHIPMENT ───────────────────────────────────────────────────
        #  Renders Port of Loading, Port of Discharge, Incoterm, etc. — two
        #  label/value pairs per row.  ``next_row`` tracks the first free row so
        #  the bank section below shifts automatically when this block is shown.
        ship_details = self._get_invoice_report_shipment_details()
        next_row = 19
        if ship_details:
            rh(next_row, 26)
            mw(next_row, 0, LC, "   \u25c6  LOGISTICS / SHIPMENT", f_sec_amber)
            next_row += 1
            for i in range(0, len(ship_details), 2):
                rn  = next_row
                rh(rn, 20)
                alt = (i % 4 == 0)
                left = ship_details[i]
                ws.write(rn, 0, "  " + (left["label"] or ""),
                         f_inv_lbl if alt else f_inv_lbl2)
                mw(rn, 1, 3, "  " + (left["value"] or ""),
                   f_inv_val if alt else f_inv_val2)
                ws.write(rn, 4, None, f_white)
                if i + 1 < len(ship_details):
                    right = ship_details[i + 1]
                    ws.write(rn, 5, "  " + (right["label"] or ""),
                             f_inv_lbl if alt else f_inv_lbl2)
                    mw(rn, 6, LC, "  " + (right["value"] or ""),
                       f_inv_val if alt else f_inv_val2)
                else:
                    ws.write(rn, 5, None, f_white)
                    mw(rn, 6, LC, "", f_white)
                next_row += 1
            # gap + gold line after logistics
            rh(next_row, 6); fill(next_row, f_white); next_row += 1
            rh(next_row, 3); fill(next_row, f_amber_str); next_row += 1

        # ── BANK DETAILS ──────────────────────────────────────────────────────────
        bank_title_row = next_row
        rh(bank_title_row, 26)
        mw(bank_title_row, 0, LC, "   \u25c6  PAYMENT / BANK DETAILS", f_sec_amber)

        # ── draw_bank_card ────────────────────────────────────────────────────────
        #
        #  Renders one bank card.
        #    col_start             = label column  (full width, never clips)
        #    col_start+1 .. col_end= value columns (merged)
        #
        #  Card height = 1 (header) + 1 (amber line) + 5 (fields) = 7 rows total
        #  → returns  start_row + 7  (next free row after this card)
        #
        CARD_ROWS = 7   # rows consumed by one card

        def draw_bank_card(start_row, col_start, col_end, bank):
            # header: currency pill + bank name
            rh(start_row, 26)
            ws.write(start_row, col_start,
                     " %s " % (bank.currency_id.name or ""), f_card_ccy)
            ws.merge_range(start_row, col_start + 1, start_row, col_end,
                           "  " + (bank.bank_name or ""), f_card_hdr)
            # thin amber divider
            rh(start_row + 1, 3)
            fill_r(start_row + 1, col_start, col_end, f_amber_ln)
            # 5 field rows
            card_fields = [
                ("BANK NAME",      bank.bank_name       or "", "text"),
                ("ACCOUNT HOLDER", bank.acc_holder_name or "", "text"),
                ("ACCOUNT NO.",    bank.acc_number      or "", "code"),
                ("IBAN",           bank.iban            or "", "code"),
                ("SWIFT / BIC",    bank.swift_bic       or "", "swift"),
            ]
            for j, (lbl, val, kind) in enumerate(card_fields):
                rn  = start_row + 2 + j
                rh(rn, 20)
                alt = (j % 2 == 0)
                lbl_f = f_card_lbl if alt else f_card_lbl2
                if kind == "swift":
                    val_f = f_card_swift  if alt else f_card_swift2
                elif kind == "code":
                    val_f = f_card_key    if alt else f_card_key2
                else:
                    val_f = f_card_val    if alt else f_card_val2
                ws.write(rn, col_start, "  " + lbl, lbl_f)
                ws.merge_range(rn, col_start + 1, rn, col_end, "  " + val, val_f)
            return start_row + CARD_ROWS

        # ── Layout engine: place cards automatically ───────────────────────────────
        #
        #  Rules:
        #    n=1  → 1 full-width card  (cols 0-8)
        #    n=2  → 2 side-by-side     (0-3 | 5-8)
        #    n=3  → row1: side-by-side, row2: 1 full-width
        #    n=4  → row1: side-by-side, row2: side-by-side
        #    n=5+ → keep pairing; odd last bank gets full-width
        #
        #  Between every row of cards a small gap row is inserted.
        #  Col 4 is kept white whenever side-by-side cards are on that row.
        #
        bank_list  = list(self.invoice_bank_account_ids)
        cur_row    = bank_title_row + 1   # first row available for cards
        idx        = 0
        white_rows = []          # collect rows where col4 needs to be white

        while idx < len(bank_list):
            remaining = len(bank_list) - idx

            if remaining == 1:
                # single card → full width
                draw_bank_card(cur_row, 0, LC, bank_list[idx])
                cur_row += CARD_ROWS
                idx     += 1
            else:
                # two side-by-side cards
                next_row_after = draw_bank_card(cur_row, 0, 3, bank_list[idx])
                draw_bank_card(cur_row, 5, LC, bank_list[idx + 1])
                # mark col-4 rows as needing white fill
                white_rows.extend(range(cur_row, cur_row + CARD_ROWS))
                cur_row  = next_row_after
                idx     += 2

            # small gap between card rows (but not after the last one)
            if idx < len(bank_list):
                rh(cur_row, 5); fill(cur_row, f_white)
                cur_row += 1

        # fill col 4 white for all side-by-side rows
        for r in white_rows:
            ws.write(r, 4, None, f_white)

        AFTER_CARDS = cur_row

        # gap + gold accent after bank section
        rh(AFTER_CARDS,     6); fill(AFTER_CARDS,     f_white)
        rh(AFTER_CARDS + 1, 3); fill(AFTER_CARDS + 1, f_amber_str)

        # ── INVOICE LINES ─────────────────────────────────────────────────────────
        IL_GAP   = AFTER_CARDS + 2
        IL_TITLE = AFTER_CARDS + 3
        rh(IL_GAP,   8); fill(IL_GAP,   f_white)
        rh(IL_TITLE, 26)
        mw(IL_TITLE, 0, LC, "   \u25c6  INVOICE LINES", f_sec_amber)

        # Table header
        TH = IL_TITLE + 1
        rh(TH, 24)
        for c1, c2, h, hf in [
            (0, 0, "#",              f_th),
            (1, 2, "DESCRIPTION",    f_th_l),
            (3, 3, "SPECIFICATIONS", f_th_l),
            (4, 4, "QTY",            f_th),
            (5, 5, "UNIT PRICE",     f_th_r),
            (6, 6, "DISC %",         f_th),
            (7, 7, "TAX",            f_th),
            (8, 8, "SUBTOTAL",       f_th_r),
        ]:
            mw(TH, c1, c2, h, hf)

        # Table rows
        product_lines = self.invoice_line_ids.filtered(
            lambda l: l.display_type == "product"
        )
        for i, line in enumerate(product_lines):
            rn   = TH + 1 + i
            alt  = (i % 2 == 0)
            name  = line.display_product_name or line.name or ""
            spec_summary = (line._get_invoice_report_specification_summary()
                            if hasattr(line, "_get_invoice_report_specification_summary")
                            else "")
            # Render each specification on its own line so nothing clips in the
            # narrow column (the summary is "L: .. | W: .. | ...").
            specs = "\n".join(p.strip() for p in spec_summary.split("|") if p.strip())
            if not specs:
                specs = "—"
            taxes = ", ".join(line.mapped("tax_ids.name")) or "-"

            # Row height grows with the number of specification lines so the
            # wrapped text always has enough vertical room.
            spec_lines = specs.count("\n") + 1 if specs and specs != "—" else 1
            row_h      = max(36, spec_lines * 14 + 8)
            rh(rn, row_h)

            ws.write(rn, 0, i + 1,                          f_td_num_a  if alt else f_td_num)
            ws.merge_range(rn, 1, rn, 2, "  " + name,       f_td_a      if alt else f_td)
            ws.write(rn, 3, specs,                           f_td_spec_a if alt else f_td_spec)
            ws.write_number(rn, 4, line.quantity    or 0.0,  f_td_c_a    if alt else f_td_c)
            ws.write_number(rn, 5, line.price_unit  or 0.0,  f_td_r_a    if alt else f_td_r)
            ws.write_number(rn, 6, line.discount    or 0.0,  f_td_disc_a if alt else f_td_disc)
            ws.write(rn, 7, taxes,                           f_td_tax_a  if alt else f_td_tax)
            ws.write_number(rn, 8, line.price_subtotal or 0.0, f_td_sub_a if alt else f_td_sub)

        last_line_row = TH + len(product_lines)

        # Separator
        SEP = last_line_row + 1
        rh(SEP, 5)
        for c in range(9): ws.write(SEP, c, None, f_gray_sep)

        # Totals
        totals = [
            ("Subtotal (%s)" % currency_name, self.amount_untaxed, False),
            ("Tax",                            self.amount_tax,     False),
            ("GRAND TOTAL",                    self.amount_total,   True),
        ]
        for i, (lbl, amt, grand) in enumerate(totals):
            rn = SEP + 1 + i
            rh(rn, 26)
            mw(rn, 0, 7,
               "  " + lbl + ("  " if grand else ""),
               f_grand_lbl if grand else f_tot_lbl)
            ws.write_number(rn, 8, amt or 0.0,
               f_grand_val if grand else f_tot_val)

        AFTER_TOT = SEP + len(totals) + 2

        # ── NOTES ─────────────────────────────────────────────────────────────────
        rh(AFTER_TOT, 20)
        mw(AFTER_TOT, 0, LC, "   \u25aa  NOTES & PAYMENT TERMS", f_notes_hdr)
        notes_text = [
            "Payment is due within 30 days from the invoice date.",
            "Please quote the invoice number in all payment communications.",
            "Bank charges, if any, are to be borne by the buyer.",
            "Goods once sold will not be taken back without prior written approval.",
            "Subject to %s jurisdiction." % (company.city or "local"),
        ]
        for i, note in enumerate(notes_text):
            rn = AFTER_TOT + 1 + i
            rh(rn, 17)
            ws.write(rn, 0, i + 1, f_note_num)
            mw(rn, 1, LC, note, f_note if i % 2 == 0 else f_note2)

        # ── SIGNATURE ─────────────────────────────────────────────────────────────
        SIG = AFTER_TOT + len(notes_text) + 2
        rh(SIG - 1, 8)
        rh(SIG, 20)
        mw(SIG, 0, 3, "  Authorised Signatory",        f_sig_hdr)
        ws.write(SIG, 4, None, f_white)
        mw(SIG, 5, LC, "  For " + (company.name or ""), f_sig_hdr)

        for rn in range(SIG + 1, SIG + 5):
            rh(rn, 18)
            ws.merge_range(rn, 0, rn, 3, "", f_sig_body)
            ws.write(rn, 4, None, f_white)
            ws.merge_range(rn, 5, rn, LC, "", f_sig_body)

        rh(SIG + 5, 14)
        mw(SIG + 5, 0, 3, "  Signature & Stamp",     f_sig_lbl)
        ws.write(SIG + 5, 4, None, f_white)
        mw(SIG + 5, 5, LC, "  Director / Manager  ", f_sig_lbl_r)

        # ── FOOTER ────────────────────────────────────────────────────────────────
        FTR = SIG + 7
        rh(FTR, 5);    fill(FTR, f_ftr_stripe)
        rh(FTR + 1, 16)
        mw(FTR + 1, 0, 4,
           "  This is a computer-generated invoice and requires no physical signature.",
           f_ftr_l)
        website = (company.website or
                   "www." + (company.name or "").lower().replace(" ", "") + ".in")
        mw(FTR + 1, 5, LC,
           website + "   |   CIN: " + (company.company_registry or "") + "  ",
           f_ftr_r)
        rh(FTR + 2, 5); fill(FTR + 2, f_black_pad)

class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    display_product_name = fields.Char(string="Display Product Name")
    product_length = fields.Float(string="Length", digits=(16, 3))
    product_width = fields.Float(string="Width", digits=(16, 3))
    product_thickness = fields.Float(string="Thickness", digits=(16, 3))
    product_color = fields.Char(string="Color")
    hs_code = fields.Char(string="HS Code")
    country_of_origin = fields.Many2one("res.country", string="Country of Origin")

    def _get_product_specification_vals(self, product=None):
        product = product or self.product_id
        if not product:
            return {
                "display_product_name": False,
                "product_length": 0.0,
                "product_width": 0.0,
                "product_thickness": 0.0,
                "product_color": False,
                "hs_code": False,
                "country_of_origin": False,
            }
        return product._get_product_specification_vals()

    @api.onchange("product_id")
    def _onchange_product_specification_fields(self):
        for line in self:
            if line.product_id:
                line.update(line._get_product_specification_vals())

    @api.model_create_multi
    def create(self, vals_list):
        tracked_fields = set(SPECIFICATION_FIELDS)
        product_ids = {
            vals.get("product_id")
            for vals in vals_list
            if vals.get("product_id")
        }
        products = {
            product.id: product
            for product in self.env["product.product"].browse(product_ids)
        }
        for vals in vals_list:
            product = products.get(vals.get("product_id"))
            if not product:
                continue
            product_vals = product._get_product_specification_vals()
            for field_name in tracked_fields - set(vals):
                vals[field_name] = product_vals[field_name]
        return super().create(vals_list)

    def _get_invoice_report_product_name(self):
        self.ensure_one()
        if self.display_product_name:
            return self.display_product_name.strip()
        if self.product_id.display_name:
            return self.product_id.display_name.strip()
        if self.name:
            return self.name.splitlines()[0].strip()
        return ""

    def _get_invoice_report_extra_description(self):
        self.ensure_one()
        if not self.name:
            return ""

        name_lines = self.name.splitlines()
        first_line = name_lines[0].strip() if name_lines else ""
        remaining_lines = "\n".join(name_lines[1:]).strip()
        candidate_names = {
            candidate
            for candidate in (
                self.display_product_name.strip() if self.display_product_name else False,
                (self.product_id.display_name or "").strip(),
            )
            if candidate
        }
        if first_line in candidate_names:
            return remaining_lines
        if candidate_names:
            return self.name.strip()
        return remaining_lines

    def _get_invoice_report_specification_summary(self):
        self.ensure_one()
        parts = []
        if self.product_length:
            parts.append(_("L: %s") % f"{self.product_length:.3f}")
        if self.product_width:
            parts.append(_("W: %s") % f"{self.product_width:.3f}")
        if self.product_thickness:
            parts.append(_("T: %s") % f"{self.product_thickness:.3f}")
        if self.product_color:
            parts.append(_("Color: %s") % self.product_color)
        if self.hs_code:
            parts.append(_("HS: %s") % self.hs_code)
        if self.country_of_origin:
            parts.append(_("COO: %s") % self.country_of_origin.display_name)
        return " | ".join(parts)
