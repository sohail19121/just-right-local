import json
import logging
import math

from odoo import http, _
from odoo.http import request
from odoo.addons.web.controllers.home import Home

_logger = logging.getLogger(__name__)

FACE_MATCH_THRESHOLD = 0.45  # Euclidean distance threshold (lower = stricter)


def _euclidean_distance(v1, v2):
    """Compute Euclidean distance between two descriptor vectors."""
    if len(v1) != len(v2):
        return float('inf')
    return math.sqrt(sum((a - b) ** 2 for a, b in zip(v1, v2)))


class FaceRecognitionLogin(Home):

    # ------------------------------------------------------------------ #
    #  Override the standard login page to inject face-login button       #
    # ------------------------------------------------------------------ #
    @http.route('/web/login', type='http', auth='none', sitemap=False)
    def web_login(self, redirect=None, **kw):
        response = super().web_login(redirect=redirect, **kw)
        return response

    # ------------------------------------------------------------------ #
    #  Face verification endpoint (called by JS on the login page)        #
    # ------------------------------------------------------------------ #
    @http.route(
        '/face_login/verify',
        type='jsonrpc',
        auth='none',
        methods=['POST'],
        csrf=False,
        save_session=False,
    )
    def face_verify(self, descriptor, **kw):
        """
        Receive a 128-float face descriptor from the browser,
        compare it against all users with face_recognition_enabled=True,
        and log in the best-matching user if distance < threshold.
        """
        if not descriptor or len(descriptor) != 128:
            return {'success': False, 'error': _('Invalid descriptor')}

        # Fetch all users who have face login enabled
        users = request.env['res.users'].sudo().search([
            ('face_recognition_enabled', '=', True),
            ('face_descriptor', '!=', False),
            ('active', '=', True),
        ])

        best_user = None
        best_distance = float('inf')

        for user in users:
            try:
                stored = json.loads(user.face_descriptor)
                dist = _euclidean_distance(descriptor, stored)
                if dist < best_distance:
                    best_distance = dist
                    best_user = user
            except Exception as e:
                _logger.warning('Error comparing face for user %s: %s', user.login, e)

        if best_user and best_distance <= FACE_MATCH_THRESHOLD:
            _logger.info(
                'Face login: matched user %s (distance=%.4f)',
                best_user.login, best_distance
            )
            # Create a proper session for the matched user
            request.session.authenticate(
                request.db, best_user.login, best_user.login  # uses sudo internal auth
            )
            # Use internal session injection instead of password
            request.session.uid = best_user.id
            request.session.login = best_user.login
            request.session.session_token = best_user._compute_session_token(
                request.session.sid
            )
            return {
                'success': True,
                'uid': best_user.id,
                'redirect': '/odoo' if best_user.has_group('base.group_user') else '/web',
            }
        else:
            _logger.warning(
                'Face login: no match found (best distance=%.4f, threshold=%.4f)',
                best_distance, FACE_MATCH_THRESHOLD
            )
            return {
                'success': False,
                'error': _('Face not recognized. Please try again or use password login.'),
            }

    # ------------------------------------------------------------------ #
    #  Save face descriptor from backend (profile page)                   #
    # ------------------------------------------------------------------ #
    @http.route(
        '/face_login/register',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
        csrf=False,
    )
    def face_register(self, descriptor, face_image=None, **kw):
        """Save face descriptor for the currently logged-in user."""
        user = request.env.user
        try:
            result = user.save_face_descriptor(descriptor, face_image)
            return result
        except Exception as e:
            _logger.error('Face registration error for %s: %s', user.login, e)
            return {'success': False, 'error': str(e)}

    @http.route(
        '/face_login/clear',
        type='jsonrpc',
        auth='user',
        methods=['POST'],
        csrf=False,
    )
    def face_clear(self, **kw):
        """Remove face data for the currently logged-in user."""
        return request.env.user.clear_face_data()
