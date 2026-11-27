from datetime import timedelta

from odoo import api, fields, models, _
from odoo.exceptions import AccessError, ValidationError

RECALL_REASONS = [
    ('no_interaction', 'Quá hạn 7 ngày không tương tác (GV0)'),
    ('employee_leave', 'Nhân sự nghỉ việc'),
    ('handover', 'Bàn giao cơ hội'),
    ('contract_complete', 'Hoàn thiện chu trình HĐ'),
]

class ThLpm3RecallHistory(models.Model):
    _name = 'th.lpm3.recall.history'
    _description = 'Lịch sử thu hồi Kho Giảng viên'
    _order = 'th_recall_date desc, id desc'

    th_lecturer_id = fields.Many2one('th.lpm3.lecturer', string='Giảng viên', required=True, ondelete='cascade', index=True)
    th_customer_code = fields.Char(related='th_lecturer_id.th_customer_code', string='Mã khách hàng', store=True, readonly=True)
    name = fields.Char(related='th_lecturer_id.name', string='Họ và tên', store=True, readonly=True)
    th_assign_date = fields.Datetime(string='Ngày cấp kho', required=True, readonly=True)
    th_previous_responsible = fields.Many2one('res.users', string='Người phụ trách trước đó', readonly=True)
    th_handover_user = fields.Many2one('res.users', string='Người tiếp nhận bàn giao', readonly=True)
    th_recall_reason = fields.Selection(RECALL_REASONS, string='Lý do thu hồi', required=True, readonly=True, index=True)
    th_recall_date = fields.Datetime(string='Ngày thu hồi', default=fields.Datetime.now, required=True, readonly=True)
    th_recall_by = fields.Many2one('res.users', string='Người thu hồi', readonly=True)
    th_is_automatic = fields.Boolean(string='Tự động', readonly=True)
    th_opportunity_ref = fields.Reference(selection=[('th.lpm3.long.opportunity', 'Cơ hội dài hạn'), ('th.lpm3.short.opportunity', 'Cơ hội ngắn hạn')], string='Cơ hội bị thu hồi', readonly=True)
    th_note = fields.Text(string='Ghi chú', readonly=True)

    def read(self, fields=None, load='_classic_read'):
        res = super().read(fields=fields, load=load)
        if not fields or 'th_opportunity_ref' in fields:
            for record in res:
                ref = record.get('th_opportunity_ref')
                if ref and isinstance(ref, str):
                    model, res_id = ref.split(',')
                    try:
                        # Check physical existence using sudo to avoid access errors
                        if not self.env[model].sudo().browse(int(res_id)).exists():
                            record['th_opportunity_ref'] = False
                        else:
                            # Check if current user has read access
                            self.env[model].browse(int(res_id)).check_access_rule('read')
                    except Exception:
                        record['th_opportunity_ref'] = False
        return res



class ThLpm3LecturerRecall(models.Model):
    _inherit = 'th.lpm3.lecturer'

    def _recall_assignments(self, reason, handover_user=False, th_note=False, automatic=False):
        recalled_at = fields.Datetime.now()
        for lecturer in self:
            previous_01 = lecturer.th_responsible_01_ids
            previous_02 = lecturer.th_responsible_02_id
            all_previous = (previous_01 | previous_02).filtered(lambda u: u.id)
            if not all_previous and reason != 'contract_complete':
                continue

            if reason in ('employee_leave', 'no_interaction'):
                teams = self.env['th.lpm3.team'].search([('th_member_ids', 'in', all_previous.ids)])
                new_responsible_ids = teams.mapped('th_manager_id').ids if teams else []
                if not new_responsible_ids:
                    new_responsible_ids = lecturer.th_manager_ids.ids or all_previous.mapped('th_lpm3_team_ids.th_manager_id').ids
            elif reason == 'handover':
                new_responsible_ids = handover_user.ids if handover_user else []
            else:
                new_responsible_ids = []

            target_user_id = new_responsible_ids[0] if new_responsible_ids else False

            # Ghi nhận lịch sử thu hồi cho các người phụ trách (01 và 02)
            if all_previous:
                for prev in all_previous:
                    self.env['th.lpm3.recall.history'].sudo().create({
                        'th_lecturer_id': lecturer.id,
                        'th_assign_date': lecturer.th_assign_date or recalled_at,
                        'th_previous_responsible': prev.id,
                        'th_handover_user': target_user_id,
                        'th_recall_reason': reason,
                        'th_recall_date': recalled_at,
                        'th_recall_by': False if automatic else self.env.user.id,
                        'th_is_automatic': automatic,
                        'th_note': th_note,
                    })
            else:
                self.env['th.lpm3.recall.history'].sudo().create({
                    'th_lecturer_id': lecturer.id,
                    'th_assign_date': lecturer.th_assign_date or recalled_at,
                    'th_previous_responsible': False,
                    'th_handover_user': False,
                    'th_recall_reason': reason,
                    'th_recall_date': recalled_at,
                    'th_recall_by': False if automatic else self.env.user.id,
                    'th_is_automatic': automatic,
                    'th_note': th_note,
                })
            
            lecturer_vals = {
                'th_responsible_01_ids': [(6, 0, new_responsible_ids)],
                'th_assignment_state': 'recalled',
            }
            if reason == 'contract_complete':
                lecturer_vals['th_responsible_02_id'] = False
            elif reason in ('employee_leave', 'no_interaction', 'handover'):
                lecturer_vals['th_responsible_02_id'] = target_user_id

            lecturer.write(lecturer_vals)
            
            if reason == 'contract_complete':
                long_opps = self.env['th.lpm3.long.opportunity'].search([('th_lecturer_id', '=', lecturer.id)])
                short_opps = self.env['th.lpm3.short.opportunity'].search([('th_lecturer_id', '=', lecturer.id)])
                long_opps.write({
                    'th_responsible_01_id': False,
                    'th_responsible_02_id': False,
                })
                short_opps.write({
                    'th_responsible_01_id': False,
                    'th_responsible_02_id': False,
                })
            elif reason in ('employee_leave', 'no_interaction', 'handover'):
                if target_user_id:
                    prev_ids = all_previous.ids
                    long_opps = self.env['th.lpm3.long.opportunity'].search([
                        ('th_lecturer_id', '=', lecturer.id),
                        '|', ('th_responsible_01_id', 'in', prev_ids), ('th_responsible_02_id', 'in', prev_ids)
                    ])
                    short_opps = self.env['th.lpm3.short.opportunity'].search([
                        ('th_lecturer_id', '=', lecturer.id),
                        '|', ('th_responsible_01_id', 'in', prev_ids), ('th_responsible_02_id', 'in', prev_ids)
                    ])
                    for opp in long_opps:
                        opp_vals = {}
                        if opp.th_responsible_01_id in all_previous:
                            opp_vals['th_responsible_01_id'] = target_user_id
                        if opp.th_responsible_02_id in all_previous:
                            opp_vals['th_responsible_02_id'] = target_user_id
                        if opp_vals:
                            opp.write(opp_vals)
                    for opp in short_opps:
                        opp_vals = {}
                        if opp.th_responsible_01_id in all_previous:
                            opp_vals['th_responsible_01_id'] = target_user_id
                        if opp.th_responsible_02_id in all_previous:
                            opp_vals['th_responsible_02_id'] = target_user_id
                        if opp_vals:
                            opp.write(opp_vals)

            approved_requests = lecturer.th_request_ids.filtered(lambda request: request.th_state_code == 'g3')
            approved_requests.with_context(lpm3_workflow_write=True).write({'th_state_id': self.env['th.lpm3.level'].search([('th_code', '=', 'g4'), ('th_program_type', '=', 'warehouse_request')], limit=1).id})
            
            if automatic:
                email_to_list = []
                for u in filter(None, list(all_previous) + list(lecturer.th_manager_ids)):
                    emp = self.env['hr.employee'].sudo().search([('user_id', '=', u.id)], limit=1)
                    if emp and getattr(emp, 'th_email', False):
                        email_to_list.append(emp.th_email)
                
                if email_to_list:
                    body_html = _('<p>Contact <b>%s</b> (%s) đã được tự động thu hồi do không tương tác quá 7 ngày.</p>') % (lecturer.name, lecturer.th_customer_code)
                    self.env['mail.mail'].sudo().create({
                        'subject': _('Thông báo thu hồi Kho Giảng viên'),
                        'body_html': body_html,
                        'email_to': ','.join(set(email_to_list)),
                        'auto_delete': True,
                    }).send()
        return True

    @api.model
    def _cron_recall_uncontacted_assignments(self):
        cutoff = fields.Date.context_today(self) - timedelta(days=7)
        
        long_opps = self.env['th.lpm3.long.opportunity'].search([
            ('th_level_code', '=', 'gv0'),
            ('th_level_date', '<=', cutoff),
            ('th_responsible_01_id', '!=', False),
            '|', ('th_level_state_id', '=', False), ('th_level_state_id.name', 'not ilike', 'đóng')
        ])
        short_opps = self.env['th.lpm3.short.opportunity'].search([
            ('th_level_code', '=', 'gv0'),
            ('th_level_date', '<=', cutoff),
            ('th_responsible_01_id', '!=', False),
            '|', ('th_level_state_id', '=', False), ('th_level_state_id.name', 'not ilike', 'đóng')
        ])
        
        for opps in (long_opps, short_opps):
            for opp in opps:
                old_responsible_01 = opp.th_responsible_01_id
                new_responsible = opp.th_manager_id
                
                opp_vals = {
                    'th_level_date': fields.Date.context_today(self)
                }
                if old_responsible_01:
                    opp_vals['th_responsible_01_id'] = new_responsible.id if new_responsible else False
                opp.write(opp_vals)
                
                email_to_list = []
                for u in filter(None, [old_responsible_01, new_responsible]):
                    emp = self.env['hr.employee'].sudo().search([('user_id', '=', u.id)], limit=1)
                    if emp and getattr(emp, 'th_email', False):
                        email_to_list.append(emp.th_email)
                
                if email_to_list:
                    web_base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
                    opp_url = f"{web_base_url}/web#id={opp.id}&model={opp._name}&view_type=form"
                    
                    if opp._name == 'th.lpm3.long.opportunity':
                        opp_details = f"Mã HL AUM: {opp.th_aum_code or 'N/A'} - Học phần: {opp.th_subject_name or 'N/A'}"
                        opp_type = "Cơ hội Dài hạn"
                    else:
                        subject_names = ', '.join(opp.th_subject_ids.mapped('display_name')) if hasattr(opp, 'th_subject_ids') and opp.th_subject_ids else 'N/A'
                        opp_details = f"Bộ môn: {subject_names}"
                        opp_type = "Cơ hội Ngắn hạn"
                        
                    old_resp_text = []
                    if old_responsible_01:
                        old_resp_text.append(f"{old_responsible_01.name} (Phụ trách 01)")
                    old_resp_str = ', '.join(old_resp_text) if old_resp_text else 'Không có'

                    body_html = f"""
                    <p>Kính gửi anh/chị,</p>
                    <p>Hệ thống xin thông báo một <b>{opp_type}</b> đã được tự động chuyển cho Quản lý do kẹt ở trạng thái GV0 quá 7 ngày không có tương tác.</p>
                    <ul>
                        <li><b>Giảng viên:</b> {opp.name} ({opp.th_customer_code})</li>
                        <li><b>Thông tin cơ hội:</b> {opp_details}</li>
                        <li><b>Người phụ trách cũ:</b> {old_resp_str}</li>
                        <li><b>Người tiếp nhận:</b> {new_responsible.name if new_responsible else 'Không có'}</li>
                    </ul>
                    <p>Vui lòng bấm vào <a href="{opp_url}">đường dẫn này</a> để truy cập vào bản ghi trên hệ thống.</p>
                    <br>
                    <p>Trân trọng,<br>Hệ thống Odoo</p>
                    """
                    self.env['mail.mail'].sudo().create({
                        'subject': f'Thông báo thu hồi tự động {opp_type}: {opp.name}',
                        'body_html': body_html,
                        'email_to': ','.join(set(email_to_list)),
                        'auto_delete': True,
                    }).send()
                
                for old_resp in filter(None, [old_responsible_01]):
                    self.env['th.lpm3.recall.history'].sudo().create({
                        'th_lecturer_id': opp.th_lecturer_id.id,
                        'th_assign_date': opp.create_date,
                        'th_previous_responsible': old_resp.id,
                        'th_handover_user': new_responsible.id if new_responsible else False,
                        'th_recall_reason': 'no_interaction',
                        'th_recall_date': fields.Datetime.now(),
                        'th_recall_by': False,
                        'th_is_automatic': True,
                        'th_opportunity_ref': f'{opp._name},{opp.id}',
                        'th_note': f'Thu hồi tự động cơ hội GV0 ({opp.name} - {opp.th_customer_code}) do không tương tác',
                    })
            
        return True
