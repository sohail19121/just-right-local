{
    'name': 'Face Recognition Login',
    'version': '19.0.1.0.0',
    'category': 'Extra Tools',
    'summary': 'Login to Odoo using face recognition via webcam',
    'description': """
        This module adds face recognition based login to Odoo.
        Users can register their face and then log in by simply
        looking at their webcam instead of entering a password.
        Uses face-api.js for in-browser face detection and matching.
    """,
    'author': 'Custom Development',
    'depends': ['web', 'base_setup'],
    'data': [
        'security/ir.model.access.csv',
        'views/res_users_views.xml',
        'views/login_template.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'face_recognition_login/static/src/css/face_login.css',
            'face_recognition_login/static/src/js/face_login.js',
        ],
        'web.assets_backend': [
            'face_recognition_login/static/src/css/face_register.css',
            'face_recognition_login/static/src/js/face_register.js',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
