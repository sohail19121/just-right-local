import base64
import json
import logging
import numpy as np

from odoo import models, fields, api, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class ResUsers(models.Model):
    _inherit = 'res.users'

    face_recognition_enabled = fields.Boolean(
        string='Face Recognition Login',
        default=False,
        help='Enable face recognition as a login method for this user.'
    )
    face_descriptor = fields.Text(
        string='Face Descriptor',
        help='Stored face descriptor (JSON array of float values) for recognition.',
        groups='base.group_system',
    )
    face_image = fields.Binary(
        string='Face Photo',
        attachment=True,
        help='Reference photo used for face recognition login.'
    )
    face_registered_at = fields.Datetime(
        string='Face Registered At',
        readonly=True,
    )

    def action_register_face(self):
        """Open face registration wizard."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Register Face'),
            'res_model': 'res.users',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': self.env.ref(
                'face_recognition_login.view_res_users_face_register'
            ).id,
            'target': 'new',
        }

    def save_face_descriptor(self, descriptor_array, face_image_b64=None):
        """
        Called from JS to persist the face descriptor.
        :param descriptor_array: list of 128 floats from face-api.js
        :param face_image_b64: base64 PNG snapshot (optional)
        """
        self.ensure_one()
        if not descriptor_array or len(descriptor_array) != 128:
            raise UserError(_('Invalid face descriptor received. Please try again.'))

        self.sudo().write({
            'face_descriptor': json.dumps(descriptor_array),
            'face_recognition_enabled': True,
            'face_registered_at': fields.Datetime.now(),
            'face_image': face_image_b64 or False,
        })
        return {'success': True}

    def clear_face_data(self):
        """Remove stored face data for this user."""
        self.ensure_one()
        self.sudo().write({
            'face_descriptor': False,
            'face_recognition_enabled': False,
            'face_image': False,
            'face_registered_at': False,
        })
        return {'success': True}
