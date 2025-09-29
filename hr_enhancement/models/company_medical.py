from odoo import models, fields, api
from odoo.exceptions import UserError, ValidationError


class CompanyMedical(models.Model):
    _name = 'company.medical'
    _rec_name = 'name'

    name = fields.Char(string='Company Name', required=True)
    medical_insurance_start_date = fields.Date(string="Medical Insurance Start Date", required=True)
    medical_insurance_end_date = fields.Date(string="Medical Insurance End Date", required=True)
    grades_ids = fields.One2many(comodel_name="company.medical.grades", inverse_name="co_medical_id", string="Grades",
                                 required=True, )

    @api.constrains('medical_insurance_start_date', 'medical_insurance_end_date')
    def validate_co_medical(self):
        if self.medical_insurance_end_date < self.medical_insurance_start_date:
            raise ValidationError('Start Date Must be before End Date')


class CompanyMedicalGrades(models.Model):
    _name = 'company.medical.grades'
    _rec_name = 'name'
    name = fields.Char(required=True)
    # coverage = fields.Float(string="Coverage %")
    co_share = fields.Float(string="Co Share %")
    emp_share = fields.Float(string="Emp Share %")
    fees = fields.Float(string="Fees")
    co_medical_id = fields.Many2one(comodel_name="company.medical")

    @api.constrains('co_share', 'emp_share')
    def validate_grade(self):
        for rec in self:
            if rec.co_share > 100 or rec.emp_share > 100 or (rec.emp_share + rec.co_share) > 100:
                raise ValidationError('The Percentage Must be Less than or equal 100 !')

    @api.onchange('co_share')
    def get_employee_share(self):
        self.emp_share = 100 - self.co_share
