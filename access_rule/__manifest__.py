# -*- coding: utf-8 -*-
{
    'name': 'Access Rule',
    'version': '19.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Employee access rules for personal and subordinate records',
    'author': 'Custom',
    'depends': [
        'hr', 'sign'
      
    ],
    'data': [
        'security/employee_rule.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
