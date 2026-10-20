import logging
import pytz
from collections import defaultdict
from datetime import datetime, timedelta
from zk.exception import ZKErrorResponse
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError

_logger = logging.getLogger(__name__)
try:
    from zk import const, ZK
    from zk.finger import Finger
except ImportError:
    _logger.error("Vui lòng cài thư viện pyzk.")


class ThBiometricDevice(models.Model):
    _name = 'th.biometric.device'
    _description = 'Máy chấm công sinh trắc học'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tên máy chấm công',
                       required=True)
    th_device_ip = fields.Char(string='Địa chỉ IP',
                            required=True)
    th_device_port = fields.Integer(string='Cổng kết nối',
                                 default=4370,
                                 required=True)
    th_device_name = fields.Char(string='Tên thiết bị')
    th_device_firmware = fields.Char(string='Phiên bản Firmware')
    th_device_serial_number = fields.Char(string='Sêri thiết bị')
    th_device_platform = fields.Char(string='Nền tảng')
    th_device_mac = fields.Char(string='Địa chỉ MAC')
    th_area = fields.Selection(selection=[('hn', 'HN'), ('hcm', 'HCM')],
                            string="Khu vực",
                            required=True,
                            default='hn')
    th_user_id = fields.Many2one('res.users', string='Người phụ trách', tracking=True)


    def device_connect(self, zk):
        """Kết nối máy chấm công với Odoo."""
        try:
            conn = zk.connect()
            return conn
        except Exception:
            return False

    def action_test_connection(self):
        """Kiểm tra tình trạng kết nối."""
        zk = ZK(self.th_device_ip, port=self.th_device_port, timeout=30, password=False, ommit_ping=False)
        try:
            if zk.connect():
                zk.disconnect()
                return {
                    'type': 'ir.actions.client',
                    'tag': 'display_notification',
                    'params': {
                        'message': 'Kết nối thành công!',
                        'type': 'success',
                        'sticky': False
                    }
                }
        except Exception as error:
            raise ValidationError(f'{error}')

    def action_get_device_information(self):
        """Lấy thông tin thiết bị."""
        for info in self:
            try:
                # Kết nối thiết bị từ địa chỉ IP và Port đã cấu hình
                zk = ZK(info.th_device_ip, port=info.th_device_port, timeout=15,
                        password=0, force_udp=False, ommit_ping=False)
            except NameError:
                raise UserError("Không tìm thấy thư viện Pyzk. Vui lòng cài với lệnh 'pip3 install pyzk'.")
            conn = self.device_connect(zk)
            if conn:
                try:
                    self.th_device_name = conn.get_device_name()
                    self.th_device_firmware = conn.get_firmware_version()
                    self.th_device_serial_number = conn.get_serialnumber()
                    self.th_device_platform = conn.get_platform()
                    self.th_device_mac = conn.get_mac()
                finally:
                    conn.disconnect()
            else:
                raise ValidationError(f'Không thể kết nối đến máy {info.name}')        
            

    def action_pull_to_staging(self, employee_ids=None, date_from=None, date_to=None):
        """
        Khởi chạy queue job pull dữ liệu từ máy chấm công vào bảng tạm.
        """
        employee_pins = list(employee_ids.mapped('pin')) if employee_ids else []
        date_from_str = fields.Date.to_string(date_from) if date_from else False
        date_to_str = fields.Date.to_string(date_to) if date_to else False

        for device in self:
            device.with_delay(
                description=f"Pull logs từ máy {device.name}",
                channel='root.biometric',
            )._job_pull_device_to_staging(employee_pins, date_from_str, date_to_str)
        return True

    def _job_pull_device_to_staging(self, employee_pins=None, date_from_str=False, date_to_str=False):
        """
        Kết nối 1 máy chấm công cụ thể, tải dữ liệu thô, lọc bước 1 (nới rộng ngày)
        và chia thành các batch nhỏ để enqueue ghi vào bảng tạm.
        """
        self.ensure_one()
        _logger.info("Queue Job: Bắt đầu pull dữ liệu từ máy %s (Khu vực: %s)", self.name, self.th_area)
        
        # Parse dates
        date_from = fields.Date.from_string(date_from_str) if date_from_str else False
        date_to = fields.Date.from_string(date_to_str) if date_to_str else False
        
        # Nới rộng ngày cho bước lọc 1
        filter_date_from = date_from - timedelta(days=1) if date_from else False
        filter_date_to = date_to + timedelta(days=1) if date_to else False

        local_tz = pytz.timezone(self.env.user.tz or 'Asia/Ho_Chi_Minh')
        conn = None
        try:
            zk = ZK(self.th_device_ip, port=self.th_device_port, timeout=30,
                    password=0, force_udp=False, ommit_ping=False)
            conn = self.device_connect(zk)
            if not conn:
                self._th_create_connection_alert_activity("Không thể kết nối tới máy chấm công")
                _logger.error("Queue Job: Không thể kết nối tới máy chấm công %s", self.name)
                return False

            self._th_resolve_connection_alert_activity()

            conn.disable_device()
            attendances = conn.get_attendance()
            
            # Đóng kết nối thiết bị ngay lập tức sau khi lấy xong dữ liệu thô
            if conn and conn.is_connect:
                conn.enable_device()
                conn.disconnect()
                conn = None

            if not attendances:
                _logger.info("Queue Job: Máy %s không có dữ liệu chấm công", self.name)
                return True

            # Lọc bước 1 trên RAM và lưu vào danh sách trung gian
            vals_list = []
            for att in attendances:
                employee_pin = ''
                if self.th_area == 'hn':
                    employee_pin = att.user_id.zfill(5)
                elif self.th_area == 'hcm':
                    employee_pin = '1' + att.user_id.zfill(5)

                if employee_pins and employee_pin not in employee_pins:
                    continue

                # Lọc nới rộng ngày
                timestamp_raw = att.timestamp
                if filter_date_from and filter_date_to:
                    att_date_raw = timestamp_raw.date()
                    if not (filter_date_from <= att_date_raw <= filter_date_to):
                        continue

                # Quy đổi múi giờ sang UTC
                local_dt = local_tz.localize(timestamp_raw, is_dst=None)
                utc_dt = local_dt.astimezone(pytz.utc).replace(tzinfo=None)
                attendance_date = local_dt.date()

                vals_list.append({
                    'th_device_id': self.id,
                    'th_area': self.th_area,
                    'th_employee_pin': employee_pin,
                    'th_timestamp_raw': fields.Datetime.to_string(timestamp_raw),
                    'th_timestamp_utc': fields.Datetime.to_string(utc_dt),
                    'th_attendance_date': fields.Date.to_string(attendance_date),
                    'th_state': 'pending',
                })

            if not vals_list:
                _logger.info("Queue Job: Không có dữ liệu chấm công nào phù hợp sau khi lọc bước 1 từ máy %s", self.name)
                return True

            # Lọc trùng lặp bằng cách chia nhỏ danh sách thành các phần 5000 và dùng direct SQL
            filtered_vals_list = []
            chunk_size = 5000
            for i in range(0, len(vals_list), chunk_size):
                chunk = vals_list[i:i + chunk_size]
                chunk_timestamps = [c['th_timestamp_raw'] for c in chunk]
                min_ts = min(chunk_timestamps)
                max_ts = max(chunk_timestamps)

                self.env.cr.execute("""
                    SELECT th_employee_pin, th_timestamp_raw
                    FROM th_biometric_attendance_log
                    WHERE th_device_id = %s
                      AND th_timestamp_raw >= %s
                      AND th_timestamp_raw <= %s
                """, (self.id, min_ts, max_ts))
                
                existing_rows = self.env.cr.fetchall()
                existing_keys = set((row[0], fields.Datetime.to_string(row[1])) for row in existing_rows)

                for vals in chunk:
                    key = (vals['th_employee_pin'], vals['th_timestamp_raw'])
                    if key not in existing_keys:
                        filtered_vals_list.append(vals)
                        existing_keys.add(key)

            if not filtered_vals_list:
                _logger.info("Queue Job: Tất cả bản ghi tải về từ máy %s đều đã tồn tại trong bảng tạm. Không tạo job ghi mới.", self.name)
                return True

            batch_size = 2000
            batches = [filtered_vals_list[i:i + batch_size] for i in range(0, len(filtered_vals_list), batch_size)]
            
            _logger.info("Queue Job: Chia %d bản ghi mới từ máy %s thành %d batch để ghi vào bảng tạm.", len(filtered_vals_list), self.name, len(batches))
            
            for index, batch in enumerate(batches):
                self.with_delay(
                    description=f"Ghi bảng tạm máy {self.name} (Batch {index + 1}/{len(batches)})",
                    channel='root.biometric',
                )._job_insert_staging_batch(batch)

        except Exception as e:
            _logger.error("Queue Job: Lỗi khi xử lý pull từ máy %s: %s", self.name, e)
            raise
        finally:
            if conn and conn.is_connect:
                conn.enable_device()
                conn.disconnect()
        return True

    def _job_insert_staging_batch(self, batch_vals):
        """
        Ghi danh sách bản ghi vào bảng tạm th.biometric.attendance.log.
        Sử dụng cơ chế bulk insert và unique constraint để tối ưu hóa hiệu năng, giảm tải truy vấn.
        """
        self.ensure_one()
        staging_model = self.env['th.biometric.attendance.log']
        if not batch_vals:
            return True

        try:
            with self.env.cr.savepoint():
                inserted_logs = staging_model.create(batch_vals)
        except Exception:
            self.env.cr.rollback()
            inserted_logs = staging_model.browse()
            for vals in batch_vals:
                try:
                    with self.env.cr.savepoint():
                        log = staging_model.create(vals)
                        inserted_logs += log
                except Exception:
                    pass

        if not inserted_logs:
            _logger.info("Batch ghi bảng tạm máy %s: Không có bản ghi mới nào được lưu.", self.name)
            return True

        _logger.info("Batch ghi bảng tạm máy %s: Đã tạo %d bản ghi mới.", self.name, len(inserted_logs))

        inserted_logs.write({'th_state': 'processing'})

        self.with_delay(
            description=f"Xử lý bảng tạm máy {self.name} sang hr.attendance",
            channel='root.biometric',
        )._job_process_staging_logs(inserted_logs.ids)

        return True

    def _job_process_staging_logs(self, log_ids, force_bypass=False):
        """
        Xử lý danh sách các bản ghi log trong bảng tạm và chuyển chúng vào hr.attendance.
        Đã được tối ưu hóa pre-fetch để chỉ sử dụng tối thiểu số query database.
        """
        staging_model = self.env['th.biometric.attendance.log']
        logs = staging_model.browse(log_ids).filtered(lambda l: l.th_state in ('pending', 'processing'))
        if not logs:
            return True

        logs.write({'th_state': 'processing'})

        pins = list(set(log.th_employee_pin for log in logs))
        employees = self.env['hr.employee'].search([
            ('pin', 'in', pins),
            ('pin', '!=', False),
            ('active', '=', True)
        ])
        employee_map = {emp.pin: emp for emp in employees}

        employee_ids = [emp.id for emp in employees]
        dates = list(set(log.th_attendance_date for log in logs))
        
        existing_atts = self.env['hr.attendance'].search([
            ('employee_id', 'in', employee_ids),
            ('th_attendance_date', 'in', dates),
        ])
        
        atts_map = defaultdict(list)
        changed_days = set() 
        
        for att in existing_atts:
            key = (att.employee_id.id, att.th_attendance_date)
            if att.th_is_changed and not force_bypass:
                changed_days.add(key)
            else:
                atts_map[key].append(att)

        # Kiểm tra thêm các ngày đã có phiếu điều chỉnh công được phê duyệt
        if not force_bypass and employee_ids and dates:
            confirmed_requests = self.env['th.attendance.request'].sudo().search([
                ('th_employee_id', 'in', employee_ids),
                ('th_date_req', 'in', dates),
                ('th_status', 'in', ['confirm']),
            ])
            for req in confirmed_requests:
                changed_days.add((req.th_employee_id.id, req.th_date_req))

        groups = defaultdict(list)
        for log in logs:
            key = (log.th_employee_pin, log.th_attendance_date)
            groups[key].append(log)
        for (employee_pin, attendance_date), group_logs in groups.items():
            employee = employee_map.get(employee_pin)
            if not employee:
                staging_model.browse(l.id for l in group_logs).write({
                    'th_state': 'error',
                    'th_error_msg': f'Không tìm thấy nhân viên với mã PIN: {employee_pin}',
                })
                continue

            # Kiểm tra xem ngày này của nhân viên đã có điều chỉnh thủ công hoặc phiếu điều chỉnh được duyệt chưa
            key = (employee.id, attendance_date)
            if not force_bypass and key in changed_days:
                _logger.info(
                    "Bỏ qua nhân viên %s ngày %s: đã có bản ghi điều chỉnh thủ công hoặc phiếu điều chỉnh công đã duyệt.",
                    employee.name, attendance_date
                )
                staging_model.browse(l.id for l in group_logs).write({
                    'th_state': 'skipped',
                    'th_error_msg': 'Ngày này đã có điều chỉnh công hoặc phiếu điều chỉnh được duyệt, bỏ qua đồng bộ.',
                })
                continue

            group_existing_atts = atts_map.get(key, [])
            group_log_ids = [l.id for l in group_logs]
            try:
                with self.env.cr.savepoint():
                    self._process_single_group_sync(
                        employee, attendance_date, group_logs, group_existing_atts
                    )
            except Exception as e:
                _logger.error(
                    "[Job] Lỗi không mong đợi khi xử lý sync cho PIN %s ngày %s: %s",
                    employee_pin, attendance_date, str(e)
                )
                staging_model.browse(group_log_ids).write({
                    'th_state': 'error',
                    'th_error_msg': f'[Job] Lỗi không mong đợi: {str(e)[:500]}',
                })

        return True

    def _process_single_group_sync(self, employee, attendance_date, logs, existing_atts):
        """
        Xử lý ghép cặp và ghi nhận hr.attendance cho 1 nhân viên trong 1 ngày,
        sử dụng danh sách log và existing_atts đã được pre-fetch.
        """
        staging_model = self.env['th.biometric.attendance.log']
        staging_model_ids = [l.id for l in logs]
        hr_attendance = self.env['hr.attendance'].with_context(skip_attendance_check=True)

        new_timestamps = []
        for log in logs:
            if log.th_timestamp_utc:
                utc_dt = fields.Datetime.from_string(log.th_timestamp_utc) if isinstance(log.th_timestamp_utc, str) else log.th_timestamp_utc
                new_timestamps.append(pytz.utc.localize(utc_dt))

        if not new_timestamps:
            staging_model.browse(staging_model_ids).write({
                'th_state': 'error',
                'th_error_msg': 'Không có dữ liệu timestamp UTC trong bảng tạm.',
            })
            return

        # Kết hợp timestamps cũ và mới
        old_timestamps = []
        for att in existing_atts:
            if att.check_in:
                old_timestamps.append(pytz.utc.localize(att.check_in))
            if att.check_out:
                old_timestamps.append(pytz.utc.localize(att.check_out))

        all_timestamps = sorted(list(set(new_timestamps + old_timestamps)))

        # Ghép cặp check_in / check_out
        vals_list_to_create = []
        for i in range(0, len(all_timestamps), 2):
            check_in_utc = all_timestamps[i].replace(tzinfo=None)
            check_out_utc = False
            if i + 1 < len(all_timestamps):
                check_out_utc = all_timestamps[i + 1].replace(tzinfo=None)

            if check_out_utc and check_in_utc == check_out_utc:
                _logger.warning(
                    "Bỏ qua cặp timestamp trùng nhau (check_in == check_out = %s) của nhân viên %s ngày %s.",
                    check_in_utc, employee.name, attendance_date
                )
                continue

            vals_list_to_create.append({
                'employee_id': employee.id,
                'check_in': check_in_utc,
                'check_out': check_out_utc,
            })

        existing_att_ids = [att.id for att in existing_atts]
        try:
            with self.env.cr.savepoint():
                # để tránh lỗi "could not serialize access due to concurrent delete"
                if existing_att_ids:
                    self.env.cr.execute(
                        "SELECT id FROM hr_attendance WHERE id = ANY(%s) FOR UPDATE NOWAIT",
                        (existing_att_ids,)
                    )
                if existing_atts:
                    hr_attendance.browse(existing_att_ids).unlink()
                if vals_list_to_create:
                    hr_attendance.create(vals_list_to_create)

            staging_model.browse(staging_model_ids).write({
                'th_state': 'done',
                'th_error_msg': False,
            })
            _logger.info(
                "Sync thành công nhân viên %s ngày %s: %d bản ghi hr.attendance.",
                employee.name, attendance_date, len(vals_list_to_create)
            )

        except Exception as e:
            error_msg = f'Lỗi constraint khi tạo bản ghi chấm công: {str(e)[:500]}'
            _logger.error(
                "[Group] Lỗi khi sync attendance cho nhân viên %s ngày %s: %s",
                employee.name, attendance_date, str(e)
            )
            staging_model.browse(staging_model_ids).write({
                'th_state': 'error',
                'th_error_msg': error_msg,
            })

    def action_process_staging_to_attendance(self, employee_ids=None, date_from=None, date_to=None, states=None, log_ids=None, force_bypass=False):
        """
        Đọc và tạo queue job xử lý các bản ghi trong bảng tạm th.biometric.attendance.log.
        :param states: Danh sách trạng thái cần xử lý, mặc định ['pending'].
        :param log_ids: Danh sách ID bản ghi log cụ thể cần xử lý nếu có.
        :param force_bypass: Cho phép bypass qua kiểm tra th_is_changed.
        """
        staging_model = self.env['th.biometric.attendance.log']

        target_states = states if states else ['pending']
        domain = [('th_state', 'in', target_states)]

        if log_ids:
            domain.append(('id', 'in', log_ids))

        device_ids = self.ids
        if device_ids:
            domain.append(('th_device_id', 'in', device_ids))

        if employee_ids:
            target_pins = set(employee_ids.mapped('pin'))
            domain.append(('th_employee_pin', 'in', list(target_pins)))

        if date_from:
            domain.append(('th_attendance_date', '>=', date_from))
        if date_to:
            domain.append(('th_attendance_date', '<=', date_to))

        logs = staging_model.search(domain)
        if not logs:
            _logger.info("Không có bản ghi %s nào trong bảng tạm.", target_states)
            return True

        logs.write({'th_state': 'processing'})  

        batch_size = 2000
        found_log_ids = logs.ids
        batches = [found_log_ids[i:i + batch_size] for i in range(0, len(found_log_ids), batch_size)]

        job_desc = "Xử lý lại thủ công bảng tạm sang hr.attendance" if force_bypass else ("Xử lý bản ghi công đang xử lý" if target_states == ['processing'] else "Xử lý bảng tạm sang hr.attendance")
        for index, batch_ids in enumerate(batches):
            target_device = self[0] if self else logs.browse(batch_ids[0]).th_device_id or self.search([], limit=1)
            target_device.with_delay(
                description=f"{job_desc} (Batch {index + 1}/{len(batches)})",
                channel='root.biometric',
            )._job_process_staging_logs(batch_ids, force_bypass=force_bypass)

        return True

    def action_download_attendance(self, employee_ids=None, date_from=None, date_to=None):
        """
        Hàm tổng hợp: push dữ liệu vào bảng tạm rồi tạo các queue job xử lý bất đồng bộ.
        """
        _logger.info("Bắt đầu quá trình tải dữ liệu chấm công (bất đồng bộ hoàn toàn).")

        if not date_from:
            date_from = fields.Date.context_today(self)
        if not date_to:
            date_to = fields.Date.context_today(self)

        self.action_pull_to_staging(
            employee_ids=employee_ids,
            date_from=date_from,
            date_to=date_to,
        )

        self.action_process_staging_to_attendance(
            states=['processing'],
            date_from=date_from,
            date_to=date_to,
        )

        message = (
            f"Đã tạo các tác vụ hàng đợi (queue job) để tải dữ liệu chấm công từ máy vào bảng tạm trong khoảng từ {date_from} đến {date_to}."
        )
        self.message_post(body=message)
        return True
    
    def schedule_attendance(self):
        """Cron job: Pull và enqueue xử lý chấm công cho tất cả thiết bị."""
        _logger.info("Bắt đầu chạy cron job tải dữ liệu chấm công.")
        for record in self.search([]):
            try:
                record.action_download_attendance()
            except Exception as e:
                _logger.error("Lỗi khi chạy cron job cho thiết bị %s: %s", record.name, e)
        _logger.info("Kết thúc cron job tải dữ liệu chấm công.")
        
    def _th_create_connection_alert_activity(self, error_message=False):
        """Tạo hoạt độgn"""
        self.ensure_one()
        
        responsible_user = self.th_user_id
        if not responsible_user:
            _logger.warning("Máy chấm công %s chưa cấu hình người phụ trách", self.name)
            return False
        
        todo_activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        if not todo_activity_type:
            return False
        
        existing_activity = self.env['mail.activity'].search([('res_model', '=', self._name),
                                                              ('res_id', '=', self.id),
                                                              ('user_id', '=', responsible_user.id),
                                                              ('activity_type_id', '=', todo_activity_type.id),
                                                              ('summary', 'like', 'Sự cố kết nối')])
        if existing_activity:
            return False
        
        summary = f"Sự cố kết nối: Máy chấm công {self.name}"
        note = f"""
            <p><strong>Cảnh báo mất kết nối máy chấm công:</strong></p>
            <ul>
                <li><strong>Tên máy:</strong> {self.name}</li>
                <li><strong>Địa chỉ IP:</strong> {self.th_device_ip}:{self.th_device_port}</li>
                <li><strong>Khu vực:</strong> {dict(self._fields['th_area'].selection).get(self.th_area, '')}</li>
                <li><strong>Chi tiết lỗi:</strong> {error_message or 'Không thể kết nối (Timeout)'}</li>
            </ul>
            <p>Vui lòng kiểm tra lại đường truyền mạng hoặc nguồn điện của máy chấm công.</p>
        """
        
        self.activity_schedule(
            act_type_xmlid='mail.mail_activity_data_todo',
            date_deadline=fields.Date.today(),
            summary=summary,
            note=note,
            user_id=responsible_user.id,
        )
        return True
    
    def _th_resolve_connection_alert_activity(self):
        """Đánh dấu hoàn thành activity cảnh báo khi máy kết nối lại thành công."""
        self.ensure_one()
        activities = self.env['mail.activity'].search([
            ('res_model', '=', self._name),
            ('res_id', '=', self.id),
            ('summary', 'like', 'Sự cố kết nối'),
        ])
        if activities:
            activities.action_feedback(feedback="Kết nối máy chấm công đã được phục hồi tự động.")


    @api.model
    def schedule_process_pending_staging(self):
        """
        Cron job: Xử lý các bản ghi pending trong bảng tạm (chạy riêng biệt).
        Dùng để đảm bảo không bỏ sót bản ghi khi queue job bị lỗi hoặc gián đoạn.
        """
        _logger.info("Cron xử lý bảng tạm: bắt đầu.")
        all_devices = self.search([])
        if all_devices:
            all_devices.action_process_staging_to_attendance(states=['pending', 'processing'])
        _logger.info("Cron xử lý bảng tạm: kết thúc.")
