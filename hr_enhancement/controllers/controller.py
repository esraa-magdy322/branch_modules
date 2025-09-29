# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

import base64
import functools
import json
import logging
import math
import re

from werkzeug import urls

from odoo import fields as odoo_fields, http, tools, _, SUPERUSER_ID
from odoo.exceptions import ValidationError, AccessError, MissingError, UserError, AccessDenied
from odoo.http import content_disposition, Controller, request, route
from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.tools import consteq
from odoo.tools.mimetypes import guess_mimetype
import datetime

File_Type = ['application/pdf', 'image/jpeg', 'image/png']  # allowed file type


class CustomerPortal(CustomerPortal):
    @http.route(['/my', '/my/home'], type='http', auth="user", website=True)
    def home(self, **kw):

        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)])
        response = super(CustomerPortal,self).home(**kw)
        response.qcontext.update({
            'employee':employee,
                })

        return response

    @http.route(['/my/employee'], type='http', auth="user", website=True)
    def employee_profile(self, **kw):
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)])
        data = {
        'employee':employee
        }
        return http.request.render("hr_enhancement.employee_template",data)

    @http.route(['/change/employee/profile/'], type='http', auth="user", method="post", csrf=False, website=True)
    def change_account_pic(self, **post):
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)])
        if post.get('attachment', False):
            file = post.get('attachment')
            attachment = file.read()
            mimetype = guess_mimetype(base64.b64decode(base64.encodebytes(attachment)))
            if mimetype in File_Type:
                employee.write({'image_1920': base64.encodebytes(attachment)})

        return request.redirect('/my/employee')

    @http.route(['/my/employee/profile'], type='http',method='post', auth="user", website=True)
    def change_phone(self, **kw):
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)])
        employee.write({'work_phone': kw.get('work_phone')})
        return request.redirect('/my/employee')

    @http.route(['/create/allowance'], type='http',method='post', auth="user", website=True)
    def create_allowance(self,**kw):
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)])

        if 'submit' in kw:
            data = {
                'payment_type':'immediately',
                'employee_id':employee.id,
                'date':kw.get('date'),
                'type':'allow',
                'reason_id':int(kw.get('reason')),
                'compute_method':kw.get('compute_method'),
                }
            if kw.get('compute_method') == 'fixed':
                data['value'] = kw.get('method_no')

            if kw.get('compute_method') == 'days':
                data['no_days'] = kw.get('method_no')

            if kw.get('compute_method') == 'hours':
                data['no_hours'] = kw.get('method_no')

            if kw.get('note'):
                data['notes'] = kw.get('note')

            rec = request.env['allow.ded'].sudo().create(data)

            return http.request.render("hr_enhancement.application_success")

        reasons = request.env['allowded.reason'].sudo().search([('type','=','allow')])
        data = {
        'employee':employee,
        'reasons':reasons,
        }
        return http.request.render("hr_enhancement.create_allowance",data)




    @http.route(['/create/loan'], type='http',method='post', auth="user", website=True)
    def create_loan(self,**kw):
        user = request.env.user
        employee = request.env['hr.employee'].sudo().search([('user_id', '=', user.id)])

        if 'submit' in kw:
            data = {
                'date_applied':odoo_fields.Date.today(),
                'loan_type':int(kw.get('loan_type')),
                'date_disb':kw.get('date_disb'),
                'department_id':employee.department_id.id,
                'company_id':employee.company_id.id,
                'employee_id':employee.id,
                'user_id':user.id,
                'principal_amount':kw.get('principal_amount'),
                'duration':kw.get('duration'),
                }
            if kw.get('note'):
                data['notes'] = kw.get('note')

            rec = request.env['employee.loan.details'].sudo().create(data)

            return http.request.render("hr_enhancement.application_success")

        loan_types = request.env['loan.type'].sudo().search([('company_id','=',employee.company_id)])
        data = {
        'employee':employee,
        'loan_types':loan_types,
        }
        return http.request.render("hr_enhancement.create_loan",data)



