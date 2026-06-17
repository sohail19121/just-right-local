{
    'name': 'Sale Approval Custom',
    'version': '19.0.2.0.0',
    'category': 'Sales',
    'summary': 'Send quotations for approval before sending to client',
    'author': 'Custom',
    'depends': ['sale_management', 'mail'],
    'data': [
        'security/sale_approval_security.xml',
        'security/ir.model.access.csv',
        'data/mail_template.xml',
        'views/sale_order_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
