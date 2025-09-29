from odoo import fields, models, api, _
from dateutil.relativedelta import relativedelta
from odoo.exceptions import UserError, ValidationError


class EndOfService(models.Model):
    _name = 'end.of.service'
    _rec_name = 'sequence'
    _inherit = 'mail.thread'
    sequence = fields.Char('', size=32, required=True, readonly=True, default=lambda self: _('New'))

    @api.model
    def create(self, waltz):
        if waltz:
            waltz['sequence'] = self.env['ir.sequence'].next_by_code('eos')
        return super(EndOfService, self).create(waltz)

    employee_id = fields.Many2one(comodel_name="hr.employee", string="", required=True, )
    joining_date = fields.Date(string="Joining Date", readonly=True)
    state = fields.Selection(string="", selection=[('draft', 'Draft'), ('approved', 'Approved'), ('paid', 'Paid'),
                                                   ('cancel', 'Cancel')],
                             required=False, default='draft')
    date = fields.Date('Date', required=True, default=fields.date.today())
    eos_type = fields.Selection(string="Type of Termination", selection=[('resign', 'Resignation'),
                                                                         ('end_of_contract', 'End Of Contract'),
                                                                         ('term', 'Termination Without indemnity Pay')],
                                required=True)
    job_id = fields.Many2one('hr.job', 'Position', related='employee_id.job_id')
    barcode = fields.Char(related='employee_id.barcode', string="Employee ID")
    home_allowance = fields.Float(string="Housing Allowance")
    transportation_allowance = fields.Float(string="Transportations")
    other_allowance = fields.Float(string="Other Allowances")
    basic_salary = fields.Float(string="Basic Salary", required=False, )
    total_salary = fields.Float(string="Total Salary", required=False, )
    day_wage = fields.Float(string="Daily Wage", required=False, )
    category_ids = fields.Many2many(related='employee_id.category_ids', string="Employee Tags", readonly=False,
                                    related_sudo=False)
    no_of_years = fields.Float(string="Length Of Service (Years)", readonly=True, required=False, )
    eos_ind_for_service_per = fields.Float(string="End of Service Indemnity for the Service Period")
    fixed_bonus = fields.Float(string="Fixed Bonus")
    total_earnings = fields.Float(string="Total Earnings", required=False, )
    prev_year_balance = fields.Float(string="Prev Year Balance")
    accrual_until_last_day = fields.Float(string="Accrual Until Last Day")
    remaining_balance = fields.Float(string="Remaining Balance")
    accrued_vacation_balance_payment = fields.Float(string="Accrued Vacation Balance Payment")

    loan_ids = fields.Many2many(comodel_name="employee.loan.details")
    total_loan_balance = fields.Float(string="Total Balance on Loan", compute='_compute_total_loan_balance')
    bonus = fields.Float(string="Bonus")
    deduction = fields.Float(string="Deduction")
    end_of_service_employee = fields.Float(string="Deduction", compute="compute_eos_employee",store=True)
    totals = fields.Float(string="Total", compute='_compute_total')

    custody_ids = fields.Many2many(comodel_name="hr.custody")
    is_have_loans = fields.Boolean()
    is_eos_done = fields.Boolean(compute="set_eos_field", store=True, readonly=True)
    is_have_custody = fields.Boolean()
    reason = fields.Text(string="Reason")

    @api.depends('total_earnings', 'total_loan_balance', 'bonus', 'deduction')
    def _compute_total(self):
        for rec in self:
            rec.totals = rec.total_earnings - rec.total_loan_balance + rec.bonus - rec.deduction

    @api.depends('employee_id')
    def set_eos_field(self):
        for rec in self:
            if rec.employee_id:
                rec.employee_id.eos_id = rec.id
                rec.is_eos_done = True
                
    @api.depends('eos_ind_for_service_per')
    def compute_eos_employee(self):
        for rec in self:
            if rec.eos_ind_for_service_per:
                rec.end_of_service_employee = rec.eos_ind_for_service_per / 12
                        
    @api.depends('loan_ids')
    def _compute_total_loan_balance(self):
        for rec in self:
            rec.total_loan_balance = 0
            for i in rec.loan_ids:
                rec.total_loan_balance += i.total_amount_due

    @api.onchange('employee_id', 'eos_type')
    def compute_info(self):
        self.custody_ids = False
        self.loan_ids = False
        self.is_have_loans = False
        self.is_have_custody = False
        emp_contract = self.env['hr.contract'].search(
            [('state', '=', 'open'), ('employee_id', '=', self.employee_id.id)],
            order='id asc',
            limit=1)
        contract_date = emp_contract.date_start
        self.joining_date = contract_date
        current_contract = self.env['hr.contract'].search(
            [('state', '=', 'open'), ('employee_id', '=', self.employee_id.id)],
            order='id desc',
            limit=1)
        self.basic_salary = current_contract.wage
        self.home_allowance = current_contract.home_allowance
        self.transportation_allowance = current_contract.transportation_allowance
        self.other_allowance = current_contract.other_allowance
        self.total_salary = self.employee_id.contract_id.total_wage
        self.day_wage = (
                                    current_contract.wage + current_contract.home_allowance + current_contract.transportation_allowance + current_contract.other_allowance) / 22
        current_date = fields.Date.from_string(self.date)
        date_of_contract = fields.Date.from_string(contract_date)
        diff = relativedelta(current_date, date_of_contract)
        self.no_of_years = diff.years
        total_salary = current_contract.wage + current_contract.home_allowance + current_contract.transportation_allowance + current_contract.other_allowance
        allocations = self.env['hr.leave.allocation'].search(
            [('employee_id', '=', self.employee_id.id), ('state', '=', 'validate')])
        current_year_allocation = 0
        previous_years_allocation = 0
        for allocation in allocations:
            if allocation.date_from.year == self.date.year:
                current_year_allocation += (allocation.number_of_days_display - allocation.leaves_taken)
            else:
                previous_years_allocation += (allocation.number_of_days_display - allocation.leaves_taken)
        self.prev_year_balance = current_year_allocation
        self.accrual_until_last_day = previous_years_allocation
        self.remaining_balance = current_year_allocation + previous_years_allocation
        self.accrued_vacation_balance_payment = self.day_wage * self.remaining_balance
        # employee_unpaid_leaves = self.env['hr.leave'].search(
        #     [('employee_id', '=', self.employee_id.id),
        #      ('state', '=', 'validate'), ('holiday_status_id', '=', unpaid_type.id),
        #      ('request_date_from', '>=', contract_date),
        #      ('request_date_from', '<=', self.date)])

        if self.eos_type == 'resign' or self.eos_type == 'end_of_contract':
            if diff.years >= 5:
                self.eos_ind_for_service_per = (total_salary / 2 * 5) + (total_salary * (diff.years - 5))
            else:
                self.eos_ind_for_service_per = ((total_salary / 2) * diff.years) / 3 * 2
            self.fixed_bonus = (current_contract.wage / 12) * diff.years
            self.total_earnings = self.eos_ind_for_service_per + self.fixed_bonus + self.accrued_vacation_balance_payment

        if self.employee_id:
            employee_custody = self.env['hr.custody'].search(
                [('employee', '=', self.employee_id.id), ('state', '=', 'approved')])
            employee_loans = self.env['employee.loan.details'].search(
                [('employee_id', '=', self.employee_id.id), ('state', '=', 'disburse')])
            if employee_custody:
                self.is_have_custody = True
                self.custody_ids = employee_custody.ids
                # self.write({'custody_ids': [(4, [employee_custody.ids])]})
            if employee_loans:
                self.is_have_loans = True
                self.loan_ids = employee_loans.ids
                # self.write({'loan_ids': [(4, [employee_loans.ids])]})

    def action_approve(self):
        employee_custody = self.env['hr.custody'].search(
            [('employee', '=', self.employee_id.id), ('state', '=', 'approved')])
        if employee_custody:
            raise ValidationError("You Must Close All Your Approved Custody First !")
        self.state = 'approved'

    def action_paid(self):
        self.state = 'paid'

    def action_cancel(self):
        self.state = 'cancel'

    def set_to_draft(self):
        self.state = 'draft'
