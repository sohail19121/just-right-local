# -*- coding: utf-8 -*-
################################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#    Copyright (C) 2025-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Bhagyadev KP (odoo@cybrosys.com)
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
#    along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
################################################################################
import datetime
import logging
import pytz
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)
try:
    from zk import ZK, const
except ImportError:
    ZK = None
    const = None
    _logger.error("Please Install pyzk library.")


class BiometricDeviceDetails(models.Model):
    """Model for configuring and connect the biometric device with odoo"""
    _name = 'biometric.device.details'
    _description = 'Biometric Device Details'

    name = fields.Char(string='Name', required=True, help='Record Name')
    device_ip = fields.Char(string='Device IP', required=True,
                            help='The IP address of the Device')
    port_number = fields.Integer(string='Port Number', required=True,
                                 help="The Port Number of the Device")
    address_id = fields.Many2one('res.partner', string='Working Address',
                                 help='Working address of the partner')
    company_id = fields.Many2one('res.company', string='Company',
                                 default=lambda
                                     self: self.env.user.company_id.id,
                                 help='Current Company')
    last_download_at = fields.Datetime(
        string='Last Synced Punch',
        readonly=True,
        copy=False,
        help='Latest biometric punch timestamp successfully processed for '
             'incremental downloads.'
    )

    def _get_zk_client(self, timeout=15):
        """Build a client without requiring ICMP ping before connect."""
        self.ensure_one()
        if ZK is None:
            raise UserError(
                _("Pyzk module not Found. Please install it"
                  "with 'pip3 install pyzk'."))
        return ZK(
            self.device_ip,
            port=self.port_number,
            timeout=timeout,
            password=0,
            force_udp=False,
            ommit_ping=True,
        )

    def _get_device_local_time(self):
        """Return the current time in the user's timezone for the device."""
        self.ensure_one()
        user_tz = self.env.context.get('tz') or self.env.user.tz or 'UTC'
        user_timezone_time = pytz.utc.localize(fields.Datetime.now())
        return user_timezone_time.astimezone(pytz.timezone(user_tz))

    def _get_utc_punching_time(self, timestamp):
        """Convert the device timestamp into a UTC datetime string."""
        self.ensure_one()
        local_tz = pytz.timezone(self.env.user.partner_id.tz or 'GMT')
        local_dt = local_tz.localize(timestamp, is_dst=None)
        utc_dt = local_dt.astimezone(pytz.utc).replace(tzinfo=None)
        return fields.Datetime.to_string(utc_dt)

    def _get_incremental_cutoff(self):
        """Return a small overlap window for incremental attendance syncs."""
        self.ensure_one()
        if not self.last_download_at:
            return False
        cutoff_dt = (
            fields.Datetime.to_datetime(self.last_download_at)
            - datetime.timedelta(minutes=1)
        )
        return fields.Datetime.to_string(cutoff_dt)

    def device_connect(self, zk):
        """Function for connecting the device with Odoo"""
        try:
            conn = zk.connect()
            return conn
        except Exception as error:
            _logger.warning(
                "Unable to connect to biometric device %s:%s: %s",
                self.device_ip,
                self.port_number,
                error,
            )
            return False

    def action_test_connection(self):
        """Checking the connection status"""
        self.ensure_one()
        zk = self._get_zk_client(timeout=30)
        conn = False
        try:
            conn = zk.connect()
            if conn:
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'message': 'Successfully Connected',
                        'type': 'success',
                        'sticky': False
                    }
                }
        except Exception as error:
            raise ValidationError(f'{error}')
        finally:
            if conn:
                conn.disconnect()
        raise ValidationError(_('Unable to connect, please check the'
                                ' parameters and network connections.'))

    def action_set_timezone(self):
        """Function to set user's timezone to device"""
        for info in self:
            zk = info._get_zk_client(timeout=15)
            conn = info.device_connect(zk)
            if conn:
                try:
                    conn.set_time(info._get_device_local_time())
                    return {
                        'type': 'ir.actions.client',
                        'tag': 'display_notification',
                        'params': {
                            'message': 'Successfully Set the Time',
                            'type': 'success',
                            'sticky': False
                        }
                    }
                finally:
                    conn.disconnect()
            else:
                raise UserError(_(
                    "Please Check the Connection"))

    def action_clear_attendance(self):
        """Methode to clear record from the zk.machine.attendance model and
        from the device"""
        for info in self:
            try:
                zk = info._get_zk_client(timeout=30)
                conn = info.device_connect(zk)
                if conn:
                    try:
                        conn.enable_device()
                        clear_data = conn.get_attendance()
                        if clear_data:
                            # Clearing data in the device
                            conn.clear_attendance()
                            # Clearing data from attendance log
                            self._cr.execute(
                                """delete from zk_machine_attendance""")
                            info.last_download_at = False
                        else:
                            raise UserError(
                                _('Unable to clear Attendance log.Are you sure '
                                  'attendance log is not empty.'))
                    finally:
                        conn.disconnect()
                else:
                    raise UserError(
                        _('Unable to connect to Attendance Device. Please use '
                          'Test Connection button to verify.'))
            except Exception as error:
                raise ValidationError(f'{error}')

    @api.model
    def cron_download(self):
        machines = self.env['biometric.device.details'].search([])
        for machine in machines:
            machine.action_download_attendance()

    def action_download_attendance(self):
        """Function to download attendance records from the device"""
        _logger.info("++++++++++++Cron Executed++++++++++++++++++++++")
        zk_attendance = self.env['zk.machine.attendance']
        hr_attendance = self.env['hr.attendance']
        employee_model = self.env['hr.employee']
        for info in self:
            _logger.info(
                "Starting biometric download for device '%s' (%s:%s)",
                info.display_name,
                info.device_ip,
                info.port_number,
            )
            zk = info._get_zk_client(timeout=15)
            conn = info.device_connect(zk)
            if conn:
                try:
                    _logger.info(
                        "Connected to device '%s' (%s:%s)",
                        info.display_name,
                        info.device_ip,
                        info.port_number,
                    )
                    conn.set_time(info._get_device_local_time())
                    conn.disable_device()  # Device Cannot be used during this time.
                    users = conn.get_users() or []
                    attendance = conn.get_attendance() or []
                    _logger.info(
                        "Fetched %s users and %s attendance rows from device '%s'",
                        len(users),
                        len(attendance),
                        info.display_name,
                    )
                    if not attendance:
                        raise UserError(_('Unable to get the attendance log, please'
                                          'try again later.'))

                    user_map = {str(uid.user_id): uid for uid in users}
                    normalized_logs = []
                    for each in attendance:
                        device_user_id = str(each.user_id)
                        atten_time = info._get_utc_punching_time(each.timestamp)
                        normalized_logs.append((each, device_user_id, atten_time))
                    latest_device_time = max(
                        (atten_time for _, _, atten_time in normalized_logs),
                        default=False,
                    )
                    incremental_cutoff = info._get_incremental_cutoff()
                    if incremental_cutoff:
                        filtered_logs = [
                            log for log in normalized_logs
                            if log[2] >= incremental_cutoff
                        ]
                        _logger.info(
                            "Device '%s': incremental cutoff %s reduced %s rows to %s",
                            info.display_name,
                            incremental_cutoff,
                            len(normalized_logs),
                            len(filtered_logs),
                        )
                    else:
                        filtered_logs = normalized_logs
                        _logger.info(
                            "Device '%s': full sync mode with %s rows",
                            info.display_name,
                            len(filtered_logs),
                        )

                    if not filtered_logs:
                        if latest_device_time and (
                            not info.last_download_at
                            or latest_device_time > fields.Datetime.to_string(
                                info.last_download_at
                            )
                        ):
                            info.last_download_at = latest_device_time
                        _logger.info(
                            "No new biometric rows to import for device '%s'",
                            info.display_name,
                        )
                        return True

                    device_user_ids = {device_user_id for _, device_user_id, _ in filtered_logs}
                    employees = employee_model.search([
                        ('device_id_num', 'in', list(device_user_ids))
                    ]) if device_user_ids else employee_model.browse()
                    employee_map = {employee.device_id_num: employee
                                    for employee in employees}

                    existing_keys = set()
                    if filtered_logs:
                        punching_times = [atten_time for _, _, atten_time in filtered_logs]
                        existing_logs = zk_attendance.search([
                            ('device_id_num', 'in', list(device_user_ids)),
                            ('punching_time', '>=', min(punching_times)),
                            ('punching_time', '<=', max(punching_times)),
                        ])
                        existing_keys = {
                            (str(log.device_id_num),
                             fields.Datetime.to_string(log.punching_time))
                            for log in existing_logs
                        }
                        _logger.info(
                            "Device '%s': %s candidate rows, %s existing biometric logs in range",
                            info.display_name,
                            len(filtered_logs),
                            len(existing_keys),
                        )

                    open_attendances = hr_attendance.sudo().search([
                        ('employee_id', 'in', employees.ids),
                        ('check_out', '=', False)
                    ]) if employees else hr_attendance.browse()
                    open_attendance_map = {
                        attendance.employee_id.id: attendance
                        for attendance in open_attendances
                    }

                    imported_count = 0
                    for row_number, (each, device_user_id, atten_time) in enumerate(
                        filtered_logs, start=1
                    ):
                        try:
                            if (device_user_id, atten_time) in existing_keys:
                                _logger.debug(
                                    "Skipping duplicate biometric row #%s for device '%s' "
                                    "[user_id=%s, punch=%s, status=%s, time=%s]",
                                    row_number,
                                    info.display_name,
                                    device_user_id,
                                    each.punch,
                                    each.status,
                                    atten_time,
                                )
                                continue

                            employee = employee_map.get(device_user_id)
                            if not employee:
                                uid = user_map.get(device_user_id)
                                employee = employee_model.create({
                                    'device_id_num': device_user_id,
                                    'name': uid.name if uid else _('Device User %s') % device_user_id
                                })
                                employee_map[device_user_id] = employee
                                _logger.info(
                                    "Created employee %s for biometric user %s on device '%s'",
                                    employee.id,
                                    device_user_id,
                                    info.display_name,
                                )

                            zk_attendance.create({
                                'employee_id': employee.id,
                                'device_id_num': device_user_id,
                                'attendance_type': str(each.status),
                                'punch_type': str(each.punch),
                                'punching_time': atten_time,
                                'address_id': info.address_id.id
                            })
                            existing_keys.add((device_user_id, atten_time))
                            imported_count += 1

                            open_attendance = open_attendance_map.get(employee.id)
                            if each.punch == 0:
                                if not open_attendance:
                                    open_attendance = hr_attendance.sudo().create({
                                        'employee_id': employee.id,
                                        'check_in': atten_time
                                    })
                                    open_attendance_map[employee.id] = open_attendance
                            elif each.punch == 1:
                                if open_attendance:
                                    open_attendance.sudo().write({
                                        'check_out': atten_time
                                    })
                                    open_attendance_map.pop(employee.id, None)
                                else:
                                    last_attendance = hr_attendance.sudo().search(
                                        [('employee_id', '=', employee.id)],
                                        order='check_in desc, id desc',
                                        limit=1,
                                    )
                                    if last_attendance:
                                        last_attendance.sudo().write({
                                            'check_out': atten_time
                                        })
                        except Exception:
                            _logger.exception(
                                "Failed processing biometric row #%s for device '%s' "
                                "[user_id=%s, raw_time=%s, normalized_time=%s, punch=%s, status=%s]",
                                row_number,
                                info.display_name,
                                device_user_id,
                                each.timestamp,
                                atten_time,
                                each.punch,
                                each.status,
                            )
                            raise

                    _logger.info(
                        "Imported %s biometric logs for device %s",
                        imported_count,
                        info.display_name,
                    )
                    if latest_device_time and (
                        not info.last_download_at
                        or latest_device_time > fields.Datetime.to_string(
                            info.last_download_at
                        )
                    ):
                        info.last_download_at = latest_device_time
                        _logger.info(
                            "Updated last synced punch for device '%s' to %s",
                            info.display_name,
                            latest_device_time,
                        )
                    return True
                except Exception:
                    _logger.exception(
                        "Biometric download failed for device '%s' (%s:%s)",
                        info.display_name,
                        info.device_ip,
                        info.port_number,
                    )
                    raise
                finally:
                    try:
                        conn.enable_device()
                    except Exception:
                        _logger.debug(
                            "Unable to re-enable biometric device %s:%s",
                            info.device_ip,
                            info.port_number,
                        )
                    conn.disconnect()
            else:
                raise UserError(_('Unable to connect, please check the'
                                  'parameters and network connections.'))

    def action_restart_device(self):
        """For restarting the device"""
        self.ensure_one()
        zk = self._get_zk_client(timeout=15)
        conn = self.device_connect(zk)
        if not conn:
            raise UserError(_('Unable to connect, please check the'
                              ' parameters and network connections.'))
        try:
            conn.restart()
        finally:
            conn.disconnect()
