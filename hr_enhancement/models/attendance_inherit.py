from odoo import models, fields, api, _
from datetime import timedelta
from datetime import datetime, date


class HRAttendance(models.Model):
    _inherit = 'hr.attendance'

    standard_time = fields.Float(string="Standard", compute="compute_all_fields", store=True, readonly=False)
    late_allowed_time = fields.Float(string="Late Allowed Time", compute="compute_all_fields", store=True, readonly=False)
    early_allowed_time = fields.Float(string="Early Leave Allowed Time", compute="compute_all_fields", store=True, readonly=False)
    expected_check_out = fields.Datetime(string="Expected Checkout", compute="compute_all_fields", store=True)
    expected_check_in = fields.Float(string="Expected in", compute="compute_all_fields", store=True, readonly=False)
    ot = fields.Float(string="Overtime", compute="compute_all_fields", store=True, readonly=False)
    late = fields.Float(string="Late", compute="compute_all_fields", store=True, readonly=False)
    early_leave = fields.Float(string="Early Leave", compute="compute_all_fields", store=True, readonly=False)
    alw_ded_id = fields.Many2one(comodel_name="allow.ded")
    checked = fields.Boolean()

    @api.onchange("employee_id", "check_in", "check_out")
    def compute_all_fields(self):
        now = datetime.now()
        today_day_name = now.strftime("%A")
        today_day_name_no = 0
        if today_day_name == "Tuesday":
            today_day_name_no = 1
        elif today_day_name == "Wednesday":
            today_day_name_no = 2
        elif today_day_name == "Thursday":
            today_day_name_no = 3
        elif today_day_name == "Friday":
            today_day_name_no = 4
        elif today_day_name == "Saturday":
            today_day_name_no = 5
        elif today_day_name == "Sunday":
            today_day_name_no = 6
        for rec in self:
            standard = 0
            late_allowed_time = 0
            early_allowed_time = 0
            current_shift_hour_from = 0
            ot = 0
            late = 0
            early_leave_c = 0
            rec.expected_check_out = False
            rec.expected_check_in = False
            if rec.check_in and rec.check_out and rec.employee_id:
                # Standard Calculation
                today_shifts = []
                for shift in rec.employee_id.resource_calendar_id.attendance_ids:
                    if int(shift.dayofweek) == today_day_name_no:
                        today_shifts.append(shift)
                check_in_hour = rec.check_in.hour + 3
                if len(today_shifts) > 1:
                    for sh in today_shifts:
                        if sh.hour_from <= check_in_hour <= sh.hour_to:
                            standard = sh.hour_to - sh.hour_from
                            current_shift_hour_from = sh.hour_from
                elif len(today_shifts) == 1:
                    if today_shifts[0].hour_from <= check_in_hour <= today_shifts[0].hour_to:
                        standard = today_shifts[0].hour_to - today_shifts[0].hour_from
                        current_shift_hour_from = today_shifts[0].hour_from
                # Allowed Time Calculation
                emp_contract = self.env['hr.contract'].search(
                    [('state', '=', 'open'), ('employee_id', '=', rec.employee_id.id)],
                    order='id desc',
                    limit=1)
                if emp_contract:
                    if emp_contract.policy_id:
                        late_allowed_time = emp_contract.policy_id.late_time
                        early_allowed_time = emp_contract.policy_id.el_time
                # Expected Checkout Calculation
                check_in_hour = (rec.check_in + timedelta(hours=2)).time()
                float_check_in_hour = check_in_hour.hour + (check_in_hour.minute / 60.0)
                rec.expected_check_in = today_shifts[0].hour_from

                if current_shift_hour_from < float_check_in_hour:
                    if (float_check_in_hour - current_shift_hour_from) >= late_allowed_time:
                        rec.expected_check_out = (rec.check_in + timedelta(hours=standard))
                    else:
                        expected_check_out = (rec.check_in.date())
                        rec.expected_check_out = datetime.strptime(
                            str(expected_check_out) + " " + '{0:02.0f}:{1:02.0f}'.format(
                                *divmod(current_shift_hour_from * 60, 60)), "%Y-%m-%d %H:%M") + timedelta(
                            hours=standard - 2)
                else:
                    expected_check_out = (rec.check_in.date())
                    rec.expected_check_out = datetime.strptime(
                        str(expected_check_out) + " " + '{0:02.0f}:{1:02.0f}'.format(
                            *divmod(current_shift_hour_from * 60, 60)), "%Y-%m-%d %H:%M") + timedelta(
                        hours=standard - 2)
                # Overtime Calculation
                if rec.check_out > rec.expected_check_out:
                    duration = rec.check_out - rec.expected_check_out
                    duration_in_s = duration.total_seconds()
                    # ot = divmod(duration_in_s, 3600)[0]
                    ot = duration_in_s / 3600
                # early_leave Calculation
                elif rec.check_out < rec.expected_check_out:
                    duration = rec.expected_check_out - rec.check_out
                    duration_in_s = duration.total_seconds()
                    # late = divmod(duration_in_s, 3600)[0]
                    early_leave_c = (duration_in_s / 3600)
                # Late Calculation
                if float_check_in_hour > rec.expected_check_in:
                    duration = float_check_in_hour - rec.expected_check_in
                    late = duration
            rec.standard_time = standard
            rec.late_allowed_time = late_allowed_time
            rec.early_allowed_time = early_allowed_time
            rec.ot = ot
            rec.late = late
            rec.early_leave = early_leave_c

    @api.model
    def create_attendance_allowance_ded(self):
        attendance_lines = self.env['hr.attendance'].search(
            [('alw_ded_id', '=', False), "|", ('ot', '>', 0), ('late', '>', 0)])
        for rec in attendance_lines:
            emp_contract = self.env['hr.contract'].search(
                [('state', '=', 'open'), ('employee_id', '=', rec.employee_id.id)],
                order='id desc',
                limit=1)
            if emp_contract:
                if emp_contract.policy_id:
                    if rec.ot > 0:
                        type = "allow"
                        reason = self.env.ref('hr_enhancement.overtime_reason')
                        if emp_contract.policy_id.overtime_base == 'basic':
                            amount = (emp_contract.policy_id.overtime_rate * emp_contract.wage * rec.ot) / (
                                    emp_contract.working_days * emp_contract.working_hours)
                        else:
                            amount = (emp_contract.policy_id.overtime_rate * emp_contract.total_wage * rec.ot) / (
                                    emp_contract.working_days * emp_contract.working_hours)
                    else:
                        type = "ded"
                        reason = self.env.ref('hr_enhancement.late_reason')
                        if emp_contract.policy_id.late_base == 'basic':
                            amount = (emp_contract.policy_id.late_rate * emp_contract.wage * rec.late) / (
                                    emp_contract.working_days * emp_contract.working_hours)
                        else:
                            amount = (emp_contract.policy_id.late_rate * emp_contract.total_wage * rec.late) / (
                                    emp_contract.working_days * emp_contract.working_hours)
                    day_shifts = []
                    day_name = rec.check_in.strftime("%A")
                    day_name_no = 0
                    if day_name == "Tuesday":
                        day_name_no = 1
                    elif day_name == "Wednesday":
                        day_name_no = 2
                    elif day_name == "Thursday":
                        day_name_no = 3
                    elif day_name == "Friday":
                        day_name_no = 4
                    elif day_name == "Saturday":
                        day_name_no = 5
                    elif day_name == "Sunday":
                        day_name_no = 6
                    for shift in rec.employee_id.resource_calendar_id.attendance_ids:
                        if int(shift.dayofweek) == day_name_no:
                            day_shifts.append(shift)
                    check_in_hour = rec.check_in.hour + 3
                    if len(day_shifts) > 1:
                        for sh in day_shifts:
                            if sh.hour_from <= check_in_hour <= sh.hour_to:
                                current_shift_hour_from = sh.hour_from
                    elif len(day_shifts) == 1:
                        if day_shifts[0].hour_from <= check_in_hour <= day_shifts[0].hour_to:
                            current_shift_hour_from = day_shifts[0].hour_from
                    if current_shift_hour_from >= 12:
                        notes = str(rec.check_in.date()) + " " + "Night Shift"
                    else:
                        notes = str(rec.check_in.date()) + " " + "Morning Shift"
                    value = {
                        'employee_id': rec.employee_id.id,
                        'date': rec.check_in.date(),
                        'type': type,
                        'value': amount,
                        'amount': amount,
                        'reason_id': reason.id,
                        'notes': notes,
                    }
                    record = self.env['allow.ded'].sudo().create(value)
                    rec.alw_ded_id = record.id
                    record.action_draft()


class HRPolicy(models.Model):
    _name = 'hr.policy'
    _rec_name = 'name'

    name = fields.Char(string='Name', readonly=True, default=lambda self: _('New'))

    @api.model
    def create(self, vals):
        result = super(HRPolicy, self).create(vals)
        x = "P"
        vals['name'] = f"{x}{self.env['ir.sequence'].next_by_code('policy.seq')}"
        result.name = vals['name']
        return result

    # overtime
    overtime_rate = fields.Float(string="Rate")
    overtime_base = fields.Selection(string="Base", selection=[('basic', 'Basic Salary'), ('total', 'Total Salary'), ],
                                     default='basic')
    # absense
    absense_rate = fields.Float(string="Rate")
    absense_base = fields.Selection(string="Base", selection=[('basic', 'Basic Salary'), ('total', 'Total Salary'), ],
                                    default='basic')
    # late
    late_time = fields.Float(string="Allowed Time")
    late_rate = fields.Float(string="Rate")
    late_base = fields.Selection(string="Base", selection=[('basic', 'Basic Salary'), ('total', 'Total Salary'), ],
                                 default='basic')
    late_compute_method = fields.Selection(string="Compute Method", selection=[('day', 'Days'), ('hour', 'Hours'), ],
                                           default='day')
    # early leave
    el_time = fields.Float(string="Allowed Time")
    el_rate = fields.Float(string="Rate")
    el_base = fields.Selection(string="Base", selection=[('basic', 'Basic Salary'), ('total', 'Total Salary'), ],
                               default='basic')
    early_compute_method = fields.Selection(string="Compute Method", selection=[('day', 'Days'), ('hour', 'Hours'), ],
                                            default='day')
