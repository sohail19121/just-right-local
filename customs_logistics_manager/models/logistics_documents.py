# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import _, fields, models


class LogisticsDocumentsMixin(models.AbstractModel):
    """Shared behaviour to file logistics records inside the Documents app.

    Records inheriting this mixin get a per-customer subfolder under their
    schema folder (Shipment, Bill of Entry, ...). Subfolders are created
    automatically the first time a document is attached to the record.
    """

    _name = "logistics.documents.mixin"
    _inherit = "documents.mixin"
    _description = "Logistics Documents Mixin"

    document_count = fields.Integer(
        string="Documents",
        compute="_compute_document_count",
    )

    # ------------------------------------------------------------------
    # Hooks to override per model
    # ------------------------------------------------------------------
    def _get_logistics_document_schema_xmlid(self):
        """Return the external id of the schema folder for this record."""
        self.ensure_one()
        return False

    def _get_document_partner(self):
        """Return the partner used to group documents into a customer folder."""
        self.ensure_one()
        return self.env["res.partner"]

    # ------------------------------------------------------------------
    # Folder resolution
    # ------------------------------------------------------------------
    def _get_logistics_document_schema_folder(self):
        self.ensure_one()
        xmlid = self._get_logistics_document_schema_xmlid()
        if not xmlid:
            return self.env["documents.document"]
        folder = self.env.ref(xmlid, raise_if_not_found=False)
        return folder or self.env["documents.document"]

    def _get_customer_documents_folder_name(self):
        self.ensure_one()
        partner = self._get_document_partner()
        return partner.display_name if partner else _("General")

    def _find_customer_documents_folder(self):
        """Return the existing per-customer subfolder, without creating it."""
        self.ensure_one()
        schema_folder = self._get_logistics_document_schema_folder()
        if not schema_folder:
            return self.env["documents.document"]
        return self.env["documents.document"].sudo().search(
            [
                ("type", "=", "folder"),
                ("folder_id", "=", schema_folder.id),
                ("name", "=", self._get_customer_documents_folder_name()),
            ],
            limit=1,
        )

    def _ensure_customer_documents_folder(self):
        """Return the per-customer subfolder, creating it when missing."""
        self.ensure_one()
        schema_folder = self._get_logistics_document_schema_folder()
        if not schema_folder:
            return self.env["documents.document"]
        Document = self.env["documents.document"].sudo()
        folder = self._find_customer_documents_folder()
        if not folder:
            partner = self._get_document_partner()
            folder = Document.create(
                {
                    "name": self._get_customer_documents_folder_name(),
                    "type": "folder",
                    "folder_id": schema_folder.id,
                    "partner_id": partner.id if partner else False,
                    "access_internal": "edit",
                    "company_id": schema_folder.company_id.id,
                }
            )
        return folder

    def _get_document_folder(self):
        """documents.mixin hook: target folder for auto-created documents."""
        self.ensure_one()
        return self._ensure_customer_documents_folder()

    # ------------------------------------------------------------------
    # Smart button
    # ------------------------------------------------------------------
    def _compute_document_count(self):
        Document = self.env["documents.document"].sudo()
        for record in self:
            folder = record._find_customer_documents_folder() if record.id else False
            if folder:
                record.document_count = Document.search_count(
                    [
                        ("type", "in", ("binary", "url")),
                        ("id", "child_of", folder.ids),
                    ]
                )
            else:
                record.document_count = 0

    def action_open_logistics_documents(self):
        self.ensure_one()
        folder = self._ensure_customer_documents_folder()
        action = self.env["ir.actions.actions"]._for_xml_id(
            "documents.document_action_preference"
        )
        return action | {
            "context": {
                "searchpanel_default_user_folder_id": str(folder.id) if folder else False,
                "default_folder_id": folder.id if folder else False,
                "no_documents_unique_folder_id": True,
            },
        }
