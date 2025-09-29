# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, AccessDenied


class AllowDedWiz(models.TransientModel):
    _name = 'allow.ded.wiz'
    _description = 'allow ded wizard'

    date_from = fields.Date(string='Date From')
    date_to = fields.Date(string='Date To')

    def create_ll(self):
        attendances = self.env['hr.attendance'].search(
            [('check_in', '<=', self.date_to), ('check_in', '>=', self.date_from), ('checked', '=', False)])
        if attendances:
            for i in attendances:
                emp_contract = self.env['hr.contract'].search(
                    [('state', '=', 'open'), ('employee_id', '=', i.employee_id.id)],
                    order='id desc',
                    limit=1)
                if not emp_contract or not emp_contract.policy_id:
                    raise UserError(
                        _('Validation Error. Employee Should hava a running contract and a policy.'))

                if i.ot:
                    reason = self.env['allowded.reason'].search([('name', '=', 'Overtime')])

                    if emp_contract.policy_id.overtime_base == "basic":
                        amount = (emp_contract.wage / emp_contract.working_days / emp_contract.working_hours) * \
                                 emp_contract.policy_id.overtime_rate * i.ot
                    else:
                        amount = (emp_contract.total_wage / emp_contract.working_days / emp_contract.working_hours) * \
                                 emp_contract.policy_id.overtime_rate * i.ot

                    self.env["allow.ded"].create(
                        {
                            "attendance_id": i.id,
                            "employee_id": i.employee_id.id,
                            "date": fields.date.today(),
                            "compute_method": "hours",
                            "no_hours": i.ot,
                            "rate": emp_contract.policy_id.overtime_rate,
                            "reason_id": reason.id,
                            "amount": amount,
                            "type": "allow",
                        }
                    )
                if i.late:
                    reason = self.env['allowded.reason'].search([('name', '=', 'Late')])
                    if emp_contract.policy_id.late_compute_method == "hour":
                        if emp_contract.policy_id.late_base == "basic":
                            amount = (emp_contract.wage / emp_contract.working_days / emp_contract.working_hours) * \
                                     emp_contract.policy_id.overtime_rate * i.late
                        else:
                            amount = (
                                             emp_contract.total_wage / emp_contract.working_days / emp_contract.working_hours) * \
                                     emp_contract.policy_id.overtime_rate * i.late
                        vals = {
                            "attendance_id": i.id,
                            "employee_id": i.employee_id.id,
                            "date": fields.date.today(),
                            "compute_method": "hours",
                            "no_hours": i.late,
                            "rate": emp_contract.policy_id.late_rate,
                            "reason_id": reason.id,
                            "amount": amount,
                            "type": "ded",
                        }
                    else:
                        if emp_contract.policy_id.late_base == "basic":
                            amount = (emp_contract.wage / emp_contract.working_days) * \
                                     emp_contract.policy_id.overtime_rate * i.late
                        else:
                            amount = (emp_contract.total_wage / emp_contract.working_days) * \
                                     emp_contract.policy_id.overtime_rate * i.late
                        vals = {
                            "attendance_id": i.id,
                            "employee_id": i.employee_id.id,
                            "date": fields.date.today(),
                            "compute_method": "days",
                            "no_days": i.late,
                            "rate": emp_contract.policy_id.late_rate,
                            "reason_id": reason.id,
                            "amount": amount,
                            "type": "ded",
                        }

                    self.env["allow.ded"].create(vals)
                if i.early_leave:
                    reason = self.env['allowded.reason'].search([('name', '=', 'Early Leave')])
                    if emp_contract.policy_id.early_compute_method == "hour":
                        if emp_contract.policy_id.el_base == "basic":
                            amount = (emp_contract.wage / emp_contract.working_days / emp_contract.working_hours) * \
                                     emp_contract.policy_id.overtime_rate * i.early_leave
                        else:
                            amount = (
                                             emp_contract.total_wage / emp_contract.working_days / emp_contract.working_hours) * \
                                     emp_contract.policy_id.overtime_rate * i.early_leave

                        vals = {
                            "attendance_id": i.id,
                            "employee_id": i.employee_id.id,
                            "date": fields.date.today(),
                            "compute_method": "hours",
                            "no_hours": i.early_leave,
                            "rate": emp_contract.policy_id.el_rate,
                            "reason_id": reason.id,
                            "amount": amount,
                            "type": "ded",
                        }
                    else:
                        if emp_contract.policy_id.el_base == "basic":
                            amount = (emp_contract.wage / emp_contract.working_days) * \
                                     emp_contract.policy_id.overtime_rate * i.early_leave
                        else:
                            amount = (emp_contract.total_wage / emp_contract.working_days) * \
                                     emp_contract.policy_id.overtime_rate * i.early_leave

                        vals = {
                            "attendance_id": i.id,
                            "employee_id": i.employee_id.id,
                            "date": fields.date.today(),
                            "compute_method": "days",
                            "no_days": i.early_leave,
                            "rate": emp_contract.policy_id.el_rate,
                            "reason_id": reason.id,
                            "amount": amount,
                            "type": "ded",
                        }
                    self.env["allow.ded"].create(vals)
                i.checked = True