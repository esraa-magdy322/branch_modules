from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError


class AllowDED(models.Model):
    _name = 'allow.ded'
    _rec_name = 'name'
    name = fields.Char(string='Name', readonly=True, default=lambda self: _('New'))

    @api.model
    def create(self, vals):
        result = super(AllowDED, self).create(vals)
        current_year = result.date.year
        if result.type == "allow":
            x = "ALW/"
            vals['name'] = f"{x}{current_year}{self.env['ir.sequence'].next_by_code('allow.seq')}"
        elif result.type == "ded":
            x = "DED/"
            vals['name'] = f"{x}{current_year}{self.env['ir.sequence'].next_by_code('deduction.seq')}"
        result.name = vals['name']
        return result

    employee_id = fields.Many2one(comodel_name="hr.employee", string="Employee", required=True, )
    attendance_id = fields.Many2one(comodel_name="hr.attendance", string="Attendance")
    date = fields.Date(string="Date", required=True)
    type = fields.Selection(string="Type", selection=[('allow', 'Allowance'), ('ded', 'Deduction'), ], required=True,
                            default='allow')
    compute_method = fields.Selection(string="Compute Method", required=True,
                                      selection=[('fixed', 'Fixed Amount'), ('days', 'Days'), ('hours', 'Hours'), ],
                                      default='fixed')
    payment_type = fields.Selection(string="Payment Type", required=True,
                                    selection=[('payroll', 'Payroll'), ('immediately', 'Immediately'), ],
                                    default='payroll')
    value = fields.Float(string="Value")
    no_days = fields.Integer(string="No Of Days")
    no_hours = fields.Float(string="No Of Hours")
    rate = fields.Float(string="Rate")
    amount = fields.Float(string="Amount", )
    notes = fields.Text(string="Notes", required=False, )
    reason_id = fields.Many2one(comodel_name="allowded.reason", string="Reason", required=True)
    state = fields.Selection(
        selection=[('draft', 'Draft'), ('dm', 'Direct Manager'), ('hr', 'HR Approval'), ('done', 'Done'),
                   ('refuse', 'Refused')],
        default='draft', )
    is_direct_manager = fields.Boolean(string='Direct Manager', compute='_compute_direct_manager')

    def action_draft(self):
        self.state = 'dm'

    def action_dm(self):
        self.state = 'hr'

    def action_hr(self):
        self.state = 'done'

    def action_approve(self):
        for rec in self:
            if rec.state == 'draft':
                rec.state = 'dm'
            elif rec.state == 'dm':
                rec.state = 'hr'
            elif rec.state == 'hr':
                rec.state = 'done'

    def action_refuse(self):
        self.state = 'refuse'

    def _compute_direct_manager(self):
        for rec in self:
            current_login = self.env.user
            if current_login.employee_id == rec.employee_id.parent_id:
                rec.is_direct_manager = True
            else:
                rec.is_direct_manager = False

    @api.constrains('compute_method')
    def compute_method_constraint(self):
        reason = self.env['allowded.reason'].search([('name', '=', 'Overtime')])
        if self.compute_method and self.reason_id and self.payment_type:
            if self.compute_method == 'hours':
                if self.attendance_id == False:
                    if self.reason_id != reason:
                        raise ValidationError('Hours Only selected with Overtime')
                    if self.payment_type != 'immediately':
                        raise ValidationError('Hours Only selected with Immediately')

    @api.onchange('compute_method', 'employee_id', 'no_days', 'no_hours', 'value', 'rate')
    def get_amount(self):
        if self.employee_id and self.compute_method:
            if self.compute_method == 'fixed':
                self.amount = self.value
            elif self.compute_method == 'days':
                emp_contract = self.env['hr.contract'].search(
                    [('state', '=', 'open'), ('employee_id', '=', self.employee_id.id)],
                    order='id desc',
                    limit=1)
                # all_allowance = emp_contract.wage + emp_contract.basic_salary + emp_contract.home_allowance + emp_contract.transportation_allowance + emp_contract.live_allowance + emp_contract.communication_allowance + emp_contract.expertise_allowance + emp_contract.other_allowance
                amount = 0
                if emp_contract.working_days > 0:
                    amount = (emp_contract.wage / emp_contract.working_days) * self.no_days
                else:
                    amount = emp_contract.wage * self.no_days
                if self.rate > 0.0:
                    amount = amount * self.rate
                self.amount = amount
            elif self.compute_method == 'hours':
                emp_contract = self.env['hr.contract'].search(
                    [('state', '=', 'open'), ('employee_id', '=', self.employee_id.id)],
                    order='id desc',
                    limit=1)
                # all_allowance = emp_contract.wage + emp_contract.basic_salary + emp_contract.home_allowance + emp_contract.transportation_allowance + emp_contract.live_allowance + emp_contract.communication_allowance + emp_contract.expertise_allowance + emp_contract.other_allowance
                if emp_contract.working_hours > 0 and emp_contract.working_days > 0:
                    amount = (
                                         emp_contract.wage / emp_contract.working_days / emp_contract.working_hours) * self.no_hours
                else:
                    amount = emp_contract.wage * self.no_hours
                if self.rate > 0.0:
                    amount = amount * self.rate
                self.amount = amount


class AllWDEDReason(models.Model):
    _name = 'allowded.reason'
    _rec_name = 'name'

    name = fields.Char(required=True)
    type = fields.Selection(string="Type", selection=[('allow', 'Allowance'), ('ded', 'Deduction'), ], required=True,
                            default='allow')
