{
    "name": "Company Home Menu Background",
    "version": "19.0.1.0.1",
    "summary": "Change the backend home menu background per company",
    "category": "Tools",
    "author": "Mohd Sohail",
    "license": "LGPL-3",
    "depends": [
        "base",
        "web_enterprise",
    ],
    "data": [
        "views/res_company_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "company_home_menu_background/static/src/js/company_home_menu_background_service.js",
            "company_home_menu_background/static/src/scss/company_home_menu_background.scss",
            "company_home_menu_background/static/src/xml/company_home_menu_background.xml",
        ],
    },
    "installable": True,
    "application": False,
}
