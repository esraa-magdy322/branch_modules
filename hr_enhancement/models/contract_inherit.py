# -*- coding: utf-8 -*-

from odoo import models, fields, api
import datetime as x
from datetime import timedelta


class HRContractInherit(models.Model):
    _inherit = 'hr.contract'
    arabic_name = fields.Char(string="Name In Arabic", related='employee_id.arabic_name')
    employee_no = fields.Char(string="Employee Number", related='employee_id.employee_no')
    religion_id = fields.Many2one(comodel_name="employee.religion", string="Religion",
                                  related='employee_id.religion_id')
    emp_insurance_type = fields.Selection(string="Employee Insurance Type",
                                          selection=[('comp', 'Company Insurance'),
                                                     ('subscriber', 'Subscriber Insurance'), ],
                                          related='employee_id.emp_insurance_type')
    # salary rules
    experience_allowance = fields.Float(string="بدل 1")
    phone_allowance = fields.Float(string="بدل 2")
    food_allowance = fields.Float(string="بدل 3")
    is_gosi = fields.Boolean(string='Eligible for gosi')
    basic_salary = fields.Float(string="الراتب الأساسى")
    home_allowance = fields.Float(string="بدل سكن")
    transportation_allowance = fields.Float(string="بدل موصلات")
    live_allowance = fields.Float(string="بدل إعاشة")
    communication_allowance = fields.Float(string="بدل إتصال")
    expertise_allowance = fields.Float(string="بدل خبرة")
    other_allowance = fields.Float(string="بدلات اخرى")
    total_wage = fields.Float(string="الراتب الكلى",compute="get_total_wage",store=True)
    working_days = fields.Integer(string="أيام العمل", default=30, )
    working_hours = fields.Integer(string="عدد ساعات العمل", default=9, )
    insurance_discount = fields.Float(string="استحقاق خصم التأمين")
    policy_id = fields.Many2one(comodel_name="hr.policy", string="Policy")

    @api.depends('wage', 'basic_salary', 'home_allowance', 'transportation_allowance', 'phone_allowance',
                  'food_allowance', 'live_allowance', 'experience_allowance',
                  'communication_allowance', 'expertise_allowance', 'other_allowance', 'insurance_discount')
    def get_total_wage(self):
        for rec in self:
            rec.total_wage = rec.wage + rec.basic_salary + rec.home_allowance + rec.phone_allowance + rec.food_allowance + rec.transportation_allowance + rec.live_allowance + rec.communication_allowance + rec.expertise_allowance + rec.other_allowance + rec.insurance_discount + rec.experience_allowance

    def get_driver_transportation_allowance(self, date_from, date_to, employee):

        external_emp_requests = self.env['transportation.request'].search(
            [('date', '<=', date_to), ('date', '>=', date_from), ('state', '=', 'done'),
             ('employee_id', '=', employee.id), ('state_id', '!=', employee.work_location_id.state_id.id)])
        allowance = 0
        while date_from <= date_to:
            internal_emp_requests = self.env['transportation.request'].search(
                [('date', '=', date_from), ('state', '=', 'done'),
                 ('employee_id', '=', employee.id), ('state_id', '=', employee.work_location_id.state_id.id)])
            if len(internal_emp_requests) > 3:
                last_internal_emp_requests = self.env['transportation.request'].search(
                    [('date', '=', date_from), ('state', '=', 'done'),
                     ('employee_id', '=', employee.id), ('state_id', '=', employee.work_location_id.state_id.id)],
                    limit=len(internal_emp_requests) - 3, order="id desc")
                for rec in last_internal_emp_requests:
                    request_fees = self.env['state.matrix'].search(
                        [('state_id', '=', rec.state_id.id), ('rule_id', '=', rec.rule_id.id)], limit=1)
                    if request_fees:
                        allowance += request_fees.fees
            date_from += x.timedelta(days=1)
        for rec in external_emp_requests:
            request_fees = self.env['state.matrix'].search(
                [('state_id', '=', rec.state_id.id), ('rule_id', '=', rec.rule_id.id)], limit=1)
            if request_fees:
                allowance += request_fees.fees
        return allowance

    def get_payroll_allow_reward(self, date_from, date_to, employee):
        reason = self.env['allowded.reason'].search([('name', '=', 'Reward')])
        allowances = self.env['allow.ded'].search(
            [('date', '<=', date_to), ('date', '>=', date_from), ('state', '=', 'done'),
             ('employee_id', '=', employee.id), ('payment_type', '=', 'payroll'), ('reason_id', '=', reason.id),
             ('payment_type', '=', 'payroll')])
        allowance = 0
        for rec in allowances:
            allowance += rec.amount
        return allowance

    def get_payroll_allow_overtime(self, date_from, date_to, employee):
        reason = self.env['allowded.reason'].search([('name', '=', 'Overtime')])
        allowances = self.env['allow.ded'].search(
            [('date', '<=', date_to), ('date', '>=', date_from), ('state', '=', 'done'),
             ('employee_id', '=', employee.id), ('payment_type', '=', 'payroll'), ('reason_id', '=', reason.id),
             ('payment_type', '=', 'payroll')])
        allowance = 0
        for rec in allowances:
            allowance += rec.amount
        return allowance

    def get_payroll_deduction_ded(self, date_from, date_to, employee):
        reason = self.env['allowded.reason'].search([('name', '=', 'Deduction')])
        deductions = self.env['allow.ded'].search(
            [('date', '<=', date_to), ('date', '>=', date_from), ('state', '=', 'done'),
             ('employee_id', '=', employee.id), ('payment_type', '=', 'payroll'), ('reason_id', '=', reason.id),
             ('payment_type', '=', 'payroll')])
        deduction = 0
        for rec in deductions:
            deduction += rec.amount
        return deduction * -1

    def get_payroll_deduction_late(self, date_from, date_to, employee):
        reason = self.env['allowded.reason'].search([('name', '=', 'Late')])
        deductions = self.env['allow.ded'].search(
            [('date', '<=', date_to), ('date', '>=', date_from), ('state', '=', 'done'),
             ('employee_id', '=', employee.id), ('payment_type', '=', 'payroll'), ('reason_id', '=', reason.id),
             ('payment_type', '=', 'payroll')])
        deduction = 0
        for rec in deductions:
            deduction += rec.amount
        return deduction * -1

    def get_immediately_allowance(self, date_from, date_to, employee):
        allowances = self.env['allow.ded'].search(
            [('date', '<=', date_to), ('date', '>=', date_from), ('state', '=', 'done'),
             ('employee_id', '=', employee.id), ('payment_type', '=', 'immediately'), ('type', '=', 'allow')])
        allowance = 0
        for rec in allowances:
            allowance += rec.amount
        return allowance

    def get_immediately_deduction(self, date_from, date_to, employee):
        deductions = self.env['allow.ded'].search(
            [('date', '<=', date_to), ('date', '>=', date_from), ('state', '=', 'done'),
             ('employee_id', '=', employee.id), ('payment_type', '=', 'immediately'), ('type', '=', 'ded')])
        deduction = 0
        for rec in deductions:
            deduction += rec.amount
        return deduction * -1
