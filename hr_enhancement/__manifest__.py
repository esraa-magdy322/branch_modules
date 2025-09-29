# -*- coding: utf-8 -*-
{
    'name': "HR Enhancement",
    'author': "Cityart",
    'category': 'HR',
    'version': '18.0.0.1.0',
    'license': 'LGPL-3',
    'depends': ['base', 'hr', 'hr_contract', 'hr_payroll', 'sale', 'transportation_request', 'hr_attendance',
                'hr_holidays', 'hr_custody', 'hr_employee_loan'],
    
    'data': [
        'security/ir.model.access.csv',
        'views/contract_inherit.xml',
        'views/employee_inherit.xml',
        'views/allow_ded.xml',
        'views/company_medical.xml',
        'views/payroll_inherit.xml',
        'views/policy_view.xml',
        'views/attendance_inherit.xml',
        'views/end_of_service.xml',
        'views/portal_info_template.xml',
        'views/create_allowance.xml',
        'views/create_loan.xml',
        'data/payroll_data.xml'
        
    ],
}
