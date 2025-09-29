# -*- coding: utf-8 -*-
###################################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#    Copyright (C) 2020-TODAY Cybrosys Technologies(<http://www.cybrosys.com>).
#    Author: cybrosys(<https://www.cybrosys.com>)
#
#    This program is free software: you can modify
#    it under the terms of the GNU Affero General Public License (AGPL) as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
###################################################################################
import pytz
import sys
import datetime
from datetime import timedelta
import logging
from .zkconst import *
from struct import unpack
from odoo import api, fields, models
from odoo import _
from odoo.exceptions import UserError, ValidationError
import os

sys.path.insert(1, os.path.abspath("./pyzk"))
from .zk import ZK

_logger = logging.getLogger(__name__)


class HrAttendance(models.Model):
    _inherit = 'hr.attendance'

    device_id = fields.Char(string='Biometric Device ID')
    punching_date = fields.Date(string='Punching Date', compute='_get_punching_date', store=True)

    @api.depends('check_in', 'check_out')
    def _get_punching_date(self):
        for rec in self:
            rec.punching_date = rec.check_in.strftime('%Y-%m-%d')

    @api.constrains('check_in', 'check_out', 'employee_id')
    def _check_validity(self):
        """ Verifies the validity of the attendance record compared to the others from the same employee.
            For the same employee we must have :
                * maximum 1 "open" attendance record (without check_out)
                * no overlapping time slices with previous employee records
        """
        for attendance in self:
            # we take the latest attendance before our check_in time and check it doesn't overlap with ours
            last_attendance_before_check_in = self.env['hr.attendance'].search([
                ('employee_id', '=', attendance.employee_id.id),
                ('check_in', '<=', attendance.check_in),
                ('id', '!=', attendance.id),
            ], order='check_in desc', limit=1)
            if last_attendance_before_check_in and last_attendance_before_check_in.check_out and last_attendance_before_check_in.check_out > attendance.check_in:
                # raise exceptions.ValidationError(_("Cannot create new attendance record for %(empl_name)s, the employee was already checked in on %(datetime)s") % {
                # 	'empl_name': attendance.employee_id.name,
                # 	'datetime': format_datetime(self.env, attendance.check_in, dt_format=False),
                # })
                pass

            if not attendance.check_out:
                # if our attendance is "open" (no check_out), we verify there is no other "open" attendance
                no_check_out_attendances = self.env['hr.attendance'].search([
                    ('employee_id', '=', attendance.employee_id.id),
                    ('check_out', '=', False),
                    ('id', '!=', attendance.id),
                ], order='check_in desc', limit=1)
                if no_check_out_attendances:
                    pass
            else:
                # we verify that the latest attendance with check_in time before our check_out time
                # is the same as the one before our check_in time computed before, otherwise it overlaps
                last_attendance_before_check_out = self.env['hr.attendance'].search([
                    ('employee_id', '=', attendance.employee_id.id),
                    ('check_in', '<', attendance.check_out),
                    ('id', '!=', attendance.id),
                ], order='check_in desc', limit=1)
                if last_attendance_before_check_out and last_attendance_before_check_in != last_attendance_before_check_out:
                    # raise exceptions.ValidationError(_("Cannot create new attendance record for %(empl_name)s, the employee was already checked in on %(datetime)s") % {
                    # 	'empl_name': attendance.employee_id.name,
                    # 	'datetime': format_datetime(self.env, last_attendance_before_check_out.check_in, dt_format=False),
                    # })
                    pass


class ZkMachine(models.Model):
    _name = 'zk.machine'

    name = fields.Char(string='Machine IP', required=True)
    port_no = fields.Integer(string='Port No', required=True)
    address_id = fields.Many2one('res.partner', string='Working Address')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.user.company_id.id)
    day_starting_time = fields.Float(string='Working Day Starting', default=8.0)
    day_ending_time = fields.Float(string='Working Day Ending', default=17.0)
    las_sync = fields.Date(string='Last Sync Date', default=fields.Date.today())

    def device_connect(self, zk):
        try:
            conn = zk.connect()
            return conn
        except:
            return False

    def clear_attendance(self):
        for info in self:
            try:
                machine_ip = info.name
                zk_port = info.port_no
                timeout = 30
                try:
                    _logger.debug('%%%%%%%%%%%%%%%%%% ZK')
                    zk = ZK(machine_ip, port=zk_port, timeout=timeout, password=0, force_udp=False, ommit_ping=True)
                    # zk = ZK('141.164.225.126', port=4370, timeout=30, password=0, force_udp=False, ommit_ping=False)
                    _logger.debug('zk to zk device ####################### %s %s', zk, machine_ip)
                except NameError:
                    raise UserError(_("Please install it with 'pip3 install pyzk'."))
                conn = self.device_connect(zk)
                _logger.debug('Connection Connectio &&&&&&&&&&&&&&&&&&&&&&&&& %s', conn)
                if conn:
                    conn.enable_device()
                    clear_data = zk.get_attendance(info.las_sync)
                    if clear_data:
                        self._cr.execute("""delete from zk_machine_attendance""")
                        conn.disconnect()
                        raise UserError(_('Attendance Records Deleted.'))
                    else:
                        raise UserError(_('Unable to clear Attendance log. Are you sure attendance log is not empty.'))
                else:
                    raise UserError(
                        _('Unable to connect to Attendance Device. Please use Test Connection button to verify.'))
            except:
                raise ValidationError(
                    'Unable to clear Attendance log. Are you sure attendance device is connected & record is not empty.')

    def getSizeUser(self, zk):
        """Checks a returned packet to see if it returned CMD_PREPARE_DATA,
        indicating that data packets are to be sent

        Returns the amount of bytes that are going to be sent"""
        command = unpack('HHHH', zk.data_recv[:8])[0]
        if command == CMD_PREPARE_DATA:
            size = unpack('I', zk.data_recv[8:12])[0]
            print("size", size)
            return size
        else:
            return False

    def zkgetuser(self, zk):
        """Start a connection with the time clock"""
        try:
            users = zk.get_users()
            print(users)
            return users
        except:
            return False

    @api.model
    def cron_download(self):
        machines = self.env['zk.machine'].search([])
        for machine in machines:
            now = datetime.now()
            if int(machine.day_ending_time) == now.hour:
                cron = self.env.ref('hr_zk_attendance.cron_download_data')
                nextcall = now + timedelta(days=1)
                nextcall = nextcall.replace(hour=int(machine.day_starting_time), minute=30, second=0, microsecond=0)
                cron.update({'nextcall': nextcall})
            machine.download_attendance()

    def download_attendance(self):

        _logger.info("++++++++++++FingerPrint Attendance Cron Executed++++++++++++++++++++++")
        zk_attendance = self.env['zk.machine.attendance']
        attendance_obj = self.env['hr.attendance']

        for info in self:

            machine_ip = info.name
            zk_port = info.port_no
            timeout = 30
            attendance_per_user = {}

            try:
                zk = ZK(machine_ip, port=zk_port, timeout=timeout, password=0, force_udp=False, ommit_ping=True)
            except NameError:
                raise UserError(_("Pyzk module not Found. Please install it with 'pip3 install pyzk'."))

            conn = self.device_connect(zk)
            if conn:
                try:
                    user = conn.get_users()
                except:
                    user = False
                try:
                    attendance = conn.get_attendance(info.las_sync)
                # attendance fields:-
                # user_id, timestamp, punch, status
                # we use value 0 of punch for fingerprint time in
                # we use value 1 of punch for fingerprint time out
                except:
                    attendance = False

                if attendance:
                    # pick only user_id from user data records and change the resulted records to list of integers
                    search_users = map(lambda l: l.user_id, user)
                    search_list_users = list(search_users)
                    filtered_users = [int(x) for x in search_list_users]
                    # employees based on filtered users
                    log_employee_ids = self.env['hr.employee'].search([('device_id', 'in', filtered_users)])
                    # search in zk.attendance.machine based on log_employee_ids
                    log_zk_attendance = zk_attendance.search([('employee_id', 'in', log_employee_ids.ids)])

                    for each in attendance:
                        # attendance_per_user dictionary used to remove users duplicate in attendance records
                        # and store last time out timestamp for particular user
                        attendance_per_user.update({
                            each.user_id: {"user_id": each.user_id,
                                           "last_time": each.timestamp if each.punch == 1 else False,
                                           "punch": each.punch},
                        })
                        attendance_time = self.get_time_zone_date(each.timestamp)
                        current_employee_id = log_employee_ids.filtered(lambda l: l.device_id == each.user_id)
                        current_log_zk_attendance = log_zk_attendance.filtered(
                            lambda l: l.employee_id.id == current_employee_id.id and l.punching_time == attendance_time)

                        if current_employee_id and not current_log_zk_attendance:
                            # it also creates in zk.report.daily.attendance
                            zk_attendance.create({'employee_id': current_employee_id.id,
                                                  'device_id': each.user_id,
                                                  'attendance_type': str(each.status),
                                                  'punch_type': str(each.punch),
                                                  'punching_time': attendance_time,
                                                  'address_id': info.address_id.id
                                                  })

                    conn.disconnect()

                    device_ids = []
                    for user_id in attendance_per_user:
                        device_ids.append(int(user_id))
                        # set first time-in for particular user
                        attendance_per_user[str(user_id)].update({
                            "first_time": self.get_first_date(attendance, user_id)
                        })

                    employee_ids = self.env['hr.employee'].search([('device_id', 'in', device_ids)])
                    exist_attendance = attendance_obj.search(
                        [('punching_date', '=', self.get_time_zone_date(datetime.today()))])
                    create_dict = {}
                    for user_id in attendance_per_user:
                        # filter employees and attendance based on current user
                        employee_id = employee_ids.filtered(lambda l: l.device_id == user_id)
                        # check if there is an employee found with the current biometric id
                        if employee_id:
                            attendance_ids = exist_attendance.filtered(lambda l: l.employee_id.id == employee_id.id)
                            # create attendance or update check_out if attendance record exist
                            if not attendance_ids:
                                create_dict.update({
                                    'employee_id': employee_id.id,
                                })
                                if attendance_per_user[str(user_id)]['first_time']:
                                    create_dict.update({
                                        'check_in': self.get_time_zone_date(
                                            attendance_per_user[str(user_id)]['first_time']),
                                    })
                                if not attendance_per_user[str(user_id)]['first_time']:
                                    create_dict.update({
                                        'check_in': self.get_time_zone_date(
                                            attendance_per_user[str(user_id)]['last_time']),
                                    })

                                if attendance_per_user[str(user_id)]['last_time']:
                                    create_dict.update({
                                        'check_out': self.get_time_zone_date(
                                            attendance_per_user[str(user_id)]['last_time']),
                                    })
                                if not attendance_per_user[str(user_id)]['last_time']:
                                    create_dict.update({
                                        'check_out': False,
                                    })
                                attendance_obj.create(create_dict)
                            else:
                                if attendance_per_user[str(user_id)]['last_time']:
                                    attendance_ids.write({'check_out': self.get_time_zone_date(
                                        attendance_per_user[str(user_id)]['last_time'])})
                    info.write({'las_sync': datetime.today()})
                    return True
                else:
                    raise UserError(_('Unable to get the attendance log, please try again later.'))
            else:
                raise UserError(_('Unable to connect, please check the parameters and network connections.'))

    def get_first_date(self, attendances, user_id):

        dates_list = []
        for attendance in attendances:
            if user_id == attendance.user_id and attendance.punch == 0:
                dates_list.append(attendance.timestamp)
        if dates_list != []:
            return dates_list[0]
        else:
            return False

    def get_time_zone_date(self, target_date):

        target_date = datetime.strptime(target_date.strftime('%Y-%m-%d %H:%M:%S'), '%Y-%m-%d %H:%M:%S')
        local_tz = pytz.timezone(
            self.env.user.partner_id.tz or 'GMT')
        local_dt = local_tz.localize(target_date, is_dst=None)
        utc_dt = local_dt.astimezone(pytz.utc)
        utc_dt = utc_dt.strftime("%Y-%m-%d %H:%M:%S")
        target_date = datetime.strptime(utc_dt, "%Y-%m-%d %H:%M:%S")

        return target_date
