# -*- coding: utf-8 -*-
from dateutil.relativedelta import relativedelta
from odoo import models, fields, api


class HREmployeeInherit(models.Model):
    _inherit = 'hr.employee'

    arabic_name = fields.Char(string="Name In Arabic")
    employee_no = fields.Char(string="Employee Number")
    passport_start_date = fields.Date(string="Passport Start Date")
    passport_end_date = fields.Date(string="Passport End Date")
    passport_attachment = fields.Binary(string="Passport Attachment")
    passport_source = fields.Char(string="Passport Source")
    identification_no_date_start = fields.Date(
        string="Identification Start Date")
    identification_no_date_end = fields.Date(string="Identification End Date")
    identification_no_attachment = fields.Binary(
        string="Identification Attachment")
    age = fields.Integer(string="Age", compute='get_employee_age')
    work_owner = fields.Char(string="Work Owner")
    work_owner_no = fields.Char(string="Work Owner Phone Number")
    medical_company_id = fields.Many2one(
        comodel_name="company.medical", string="Company Name")
    # grades_ids = fields.One2many(comodel_name="company.medical.grades", related='medical_company_id.grades_ids')
    medical_company_grade_id = fields.Many2one(
        comodel_name="company.medical.grades", string="Medical Grade")
    medical_insurance_no = fields.Char(string="Medical Insurance No")
    medical_insurance_start_date = fields.Date(
        string="Medical Insurance Start Date")
    medical_insurance_end_date = fields.Date(
        string="Medical Insurance End Date")
    emp_share = fields.Float()
    fees = fields.Float()
    employee_type_x = fields.Selection(string="Employee Type",
                                       selection=[('official', 'Official'), ('contractor', 'Contractor'),
                                                  ('freelance', 'Freelance')])
    family_ids = fields.One2many(
        comodel_name="employee.family", inverse_name="employee_id")
    religion_id = fields.Many2one(
        comodel_name="employee.religion", string="Religion", required=False, )
    accommodation_no = fields.Char(string="Accommodation Number")
    accommodation_start_date = fields.Date(string="Accommodation Start Date")
    accommodation_end_date = fields.Date(string="Accommodation End Date")
    # visa_no = fields.Char(string="Visa Number")
    # visa_end_date = fields.Date(string="Visa End Date")
    accommodation_job = fields.Char(string="Job in Accommodation")
    bank_name_id = fields.Many2one(comodel_name="res.bank", string="Bank Name")
    bank_iban = fields.Char(string="Bank Iban")
    warranty = fields.Selection(string="Warranty",
                                selection=[('with', 'With Warranty'), ('without', 'Without Warranty'), ])
    emp_insurance_type = fields.Selection(string="Employee Insurance Type",
                                          selection=[('comp', 'Company Insurance'),
                                                     ('subscriber', 'Subscriber Insurance'), ])
    # Allowance fields
    joining_date = fields.Date(
        string='Joining Date', related='contract_id.date_start')
    time_off = fields.Float(
        string='Time off', compute='compute_time_off_allowance', store=True, readonly=True)
    time_off_period = fields.Selection(string='Time off Period', selection=[
                                       ('21', '21'), ('30', '30')])
    is_five_years = fields.Boolean(
        string='Is 5 Years', compute='compute_years', store=True, readonly=True)
    eos_id = fields.Many2one(comodel_name='end.of.service', string='EOS')
    end_of_service = fields.Float(
        string='End of Service', related='eos_id.end_of_service_employee', readonly=True, store=True)

    @api.depends('joining_date')
    def compute_years(self):
        today = fields.Date.today()
        for rec in self:
            if rec.joining_date:
                if today.year - rec.joining_date.year >= 5:
                    rec.is_five_years = True
                else:
                    rec.is_five_years = False

    @api.depends('joining_date', 'time_off_period')
    def compute_time_off_allowance(self):
        today = fields.Date.today()
        for rec in self:
            if rec.joining_date:
                result = 0
                if today.year - rec.joining_date.year >= 5 or rec.time_off_period == '30':
                    result = rec.contract_id.total_wage / 12
                elif rec.time_off_period == '21':
                    result = rec.contract_id.total_wage / 24

                rec.time_off = result

    @api.onchange('medical_company_id')
    def get_insurance_dates(self):
        if self.medical_company_id and self.emp_insurance_type == 'subscriber':
            ids_list = []
            self.medical_insurance_start_date = self.medical_company_id.medical_insurance_start_date
            self.medical_insurance_end_date = self.medical_company_id.medical_insurance_end_date
            for rec in self.medical_company_id.grades_ids:
                if rec.emp_share > 0:
                    ids_list.append(rec.id)
            domain = {'medical_company_grade_id': [('id', 'in', ids_list)]}
            return {'domain': domain}
        elif self.medical_company_id and self.emp_insurance_type == 'comp':
            ids_list = []
            self.medical_insurance_start_date = self.medical_company_id.medical_insurance_start_date
            self.medical_insurance_end_date = self.medical_company_id.medical_insurance_end_date
            for rec in self.medical_company_id.grades_ids:
                if rec.emp_share == 0:
                    ids_list.append(rec.id)
            domain = {'medical_company_grade_id': [('id', 'in', ids_list)]}
            return {'domain': domain}

    @api.onchange('medical_company_grade_id')
    def get_insurance_fees(self):
        if self.medical_company_grade_id:
            if self.medical_company_grade_id.emp_share > 0:
                self.emp_share = self.medical_company_grade_id.emp_share
                self.fees = self.medical_company_grade_id.fees * \
                    (self.emp_share / 100)
            else:
                self.emp_share = 0
                self.fees = 0

    @api.depends('birthday')
    def get_employee_age(self):
        self.age = 0
        if self.birthday:
            current_date = fields.Date.from_string(fields.date.today())
            birthday = fields.Date.from_string(self.birthday)
            diff = relativedelta(current_date, birthday)
            self.age = diff.years
    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        if operator == 'ilike':
            args = ['|', ('name', '=ilike', name), ('employee_no', operator, name)]
            return self._search(args, limit=limit, access_rights_uid=name_get_uid)

        return super()._name_search(name, args=args, operator=operator, limit=limit, name_get_uid=name_get_uid)

class EmployeeFamilyMembers(models.Model):
    _name = 'employee.family'
    _rec_name = 'name'
    name = fields.Char(string="Name", required=True)
    gender = fields.Selection(string="Gender", selection=[(
        'male', 'Male'), ('female', 'Female')], required=True)
    birthday = fields.Date(string="Birthday")
    age = fields.Integer(string="Age", compute='get_employee_age')
    employee_id = fields.Many2one(comodel_name="hr.employee")

    @api.depends('birthday')
    def get_employee_age(self):
        self.age = 0
        if self.birthday:
            current_date = fields.Date.from_string(fields.date.today())
            birthday = fields.Date.from_string(self.birthday)
            diff = relativedelta(current_date, birthday)
            self.age = diff.years


class EmployeeReligion(models.Model):
    _name = 'employee.religion'
    _rec_name = 'name'
    name = fields.Char()


class ResPartnerInherit(models.Model):
    _inherit = 'res.partner'
    building_number = fields.Char(string='Building Number')
    postal_code = fields.Char(string="Postal Code")
    additional_code = fields.Char(string="Additional Code")
    unified_number = fields.Char(string="Unified Number")
