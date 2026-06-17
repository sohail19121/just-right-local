{
    'name': 'Partner Map Preview',
    'version': '19.0.1.0.0',
    'summary': 'Show map preview on partner form when lat/lng is set',
    'depends': ['base', 'base_geolocalize'],
    'data': [
        'views/res_partner_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'contact_localization/static/src/js/map_widget.js',
            'contact_localization/static/src/xml/map_widget.xml',
        ],
    },
    'installable': True,
    'license': 'LGPL-3',
}