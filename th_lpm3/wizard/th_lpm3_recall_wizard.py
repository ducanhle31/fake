from odoo import api, fields, models, _
from odoo.exceptions import ValidationError

class ThLpm3RecallWizard(models.TransientModel):
    _name = 'th.lpm3.recall.wizard'
    _description = 'Thu hồi Kho Giảng viên'

    th_lecturer_ids = fields.Many2many('th.lpm3.lecturer', string='Giảng viên', readonly=True)
    th_recall_reason = fields.Selection(
        [('employee_leave', 'Nhân sự nghỉ việc'), ('contract_complete', 'Hoàn thiện chu trình HĐ')],
        string='Lý do', required=True, default='employee_leave'
    )
    th_user_ids = fields.Many2many(
        'res.users', 'th_lpm3_recall_wizard_users_rel', 'wizard_id', 'user_id',
        string='Nhân sự nghỉ việc',
        domain=[('share', '=', False)]
    )
    th_note = fields.Text(string='Ghi chú')

    @api.model
    def default_get(self, fields_list):
        res = super(ThLpm3RecallWizard, self).default_get(fields_list)
        active_model = self.env.context.get('active_model')
        active_ids = self.env.context.get('active_ids')
        if active_model and active_ids:
            if active_model == 'th.lpm3.lecturer':
                lecturers = self.env['th.lpm3.lecturer'].browse(active_ids)
                res['th_lecturer_ids'] = [(6, 0, active_ids)]
                users = (lecturers.mapped('th_responsible_01_ids') | lecturers.mapped('th_responsible_02_id')).filtered(lambda u: u.id)
                if users:
                    res['th_user_ids'] = [(6, 0, users.ids)]
            elif active_model in ('th.lpm3.long.opportunity', 'th.lpm3.short.opportunity'):
                opportunities = self.env[active_model].browse(active_ids)
                lecturer_ids = opportunities.mapped('th_lecturer_id').ids
                res['th_lecturer_ids'] = [(6, 0, lecturer_ids)]
                users = (opportunities.mapped('th_responsible_01_id') | opportunities.mapped('th_responsible_02_id')).filtered(lambda u: u.id)
                if users:
                    res['th_user_ids'] = [(6, 0, users.ids)]
        return res

    def action_confirm(self):
        self.ensure_one()
        if not (self.env.user.has_group('th_lpm3.group_lpm3_admin') or self.env.user.has_group('th_lpm3.group_lpm3_center_manager') or self.env.user.has_group('th_lpm3.group_lpm3_team_manager')):
            raise ValidationError(_('Chỉ Quản lý LPM3 được thu hồi contact.'))

        active_model = self.env.context.get('active_model')

        if self.th_recall_reason == 'employee_leave':
            active_ids = self.env.context.get('active_ids')
            if not active_ids:
                return {'type': 'ir.actions.act_window_close'}

            # Xác định chính xác nhân sự nghỉ việc cần thu hồi (cả người phụ trách 01 và 02)
            if self.th_user_ids:
                leaving_users = self.th_user_ids
            elif active_model in ('th.lpm3.long.opportunity', 'th.lpm3.short.opportunity'):
                opportunities = self.env[active_model].browse(active_ids)
                leaving_users = (opportunities.mapped('th_responsible_01_id') | opportunities.mapped('th_responsible_02_id')).filtered(lambda u: u.id)
            else:
                selected_lecturers = self.env['th.lpm3.lecturer'].browse(active_ids)
                leaving_users = (selected_lecturers.mapped('th_responsible_01_ids') | selected_lecturers.mapped('th_responsible_02_id')).filtered(lambda u: u.id)

            if not leaving_users:
                raise ValidationError(_("Vui lòng chọn nhân sự nghỉ việc cần thu hồi."))

            for user in leaving_users:
                # 1. Tìm quản lý của nhân sự nghỉ việc
                team = self.env['th.lpm3.team'].search([('th_member_ids', 'in', user.id)], limit=1)
                manager = team.th_manager_id if team and team.th_manager_id else False
                if not manager and user.th_lpm3_team_ids:
                    manager = user.th_lpm3_team_ids[0].th_manager_id
                if not manager and user.th_manager_team_ids:
                    center_group = self.env.ref('th_lpm3.group_lpm3_center_manager', raise_if_not_found=False)
                    if center_group:
                        center_manager = self.env['res.users'].search([('groups_id', 'in', center_group.id)], limit=1)
                        if center_manager:
                            manager = center_manager
                if not manager:
                    manager = self.env.user

                # 2. Thu hồi TẤT CẢ cơ hội dài hạn của nhân sự nghỉ việc (người phụ trách 01 hoặc 02) về cho Quản lý
                long_opps = self.env['th.lpm3.long.opportunity'].search([
                    '|', ('th_responsible_01_id', '=', user.id), ('th_responsible_02_id', '=', user.id)
                ])
                for opp in long_opps:
                    opp_vals = {}
                    if opp.th_responsible_01_id.id == user.id:
                        opp_vals['th_responsible_01_id'] = manager.id if manager else False
                    if opp.th_responsible_02_id.id == user.id:
                        opp_vals['th_responsible_02_id'] = manager.id if manager else False

                    if opp.th_lecturer_id:
                        self.env['th.lpm3.recall.history'].sudo().create({
                            'th_lecturer_id': opp.th_lecturer_id.id,
                            'th_assign_date': opp.create_date,
                            'th_previous_responsible': user.id,
                            'th_handover_user': manager.id if manager else False,
                            'th_recall_reason': 'employee_leave',
                            'th_opportunity_ref': '%s,%s' % ('th.lpm3.long.opportunity', opp.id),
                            'th_note': self.th_note,
                            'th_recall_by': self.env.user.id,
                        })
                    opp.write(opp_vals)

                # 3. Thu hồi TẤT CẢ cơ hội ngắn hạn của nhân sự nghỉ việc (người phụ trách 01 hoặc 02) về cho Quản lý
                short_opps = self.env['th.lpm3.short.opportunity'].search([
                    '|', ('th_responsible_01_id', '=', user.id), ('th_responsible_02_id', '=', user.id)
                ])
                for opp in short_opps:
                    opp_vals = {}
                    if opp.th_responsible_01_id.id == user.id:
                        opp_vals['th_responsible_01_id'] = manager.id if manager else False
                    if opp.th_responsible_02_id.id == user.id:
                        opp_vals['th_responsible_02_id'] = manager.id if manager else False

                    if opp.th_lecturer_id:
                        self.env['th.lpm3.recall.history'].sudo().create({
                            'th_lecturer_id': opp.th_lecturer_id.id,
                            'th_assign_date': opp.create_date,
                            'th_previous_responsible': user.id,
                            'th_handover_user': manager.id if manager else False,
                            'th_recall_reason': 'employee_leave',
                            'th_opportunity_ref': '%s,%s' % ('th.lpm3.short.opportunity', opp.id),
                            'th_note': self.th_note,
                            'th_recall_by': self.env.user.id,
                        })
                    opp.write(opp_vals)

                # 4. Thu hồi trong Kho GV: Thu hồi nhân sự nghỉ việc ở vai trò 01 hoặc 02, KHÔNG ảnh hưởng người phụ trách khác
                lecturers = self.env['th.lpm3.lecturer'].search([
                    '|', ('th_responsible_01_ids', 'in', user.id), ('th_responsible_02_id', '=', user.id)
                ])

                for lecturer in lecturers:
                    lec_vals = {}
                    is_resp_01 = user.id in lecturer.th_responsible_01_ids.ids
                    is_resp_02 = lecturer.th_responsible_02_id.id == user.id

                    if is_resp_01:
                        # Giữ nguyên toàn bộ các người phụ trách 01 khác
                        other_responsibles = [uid for uid in lecturer.th_responsible_01_ids.ids if uid != user.id]
                        new_resp_ids = list(other_responsibles)
                        if manager and manager.id not in new_resp_ids:
                            new_resp_ids.append(manager.id)
                        lec_vals['th_responsible_01_ids'] = [(6, 0, new_resp_ids)]
                        # CHỈ chuyển trạng thái cấp kho về 'recalled' nếu nhân sự nghỉ việc là người duy nhất phụ trách
                        if not other_responsibles and not (lecturer.th_responsible_02_id and lecturer.th_responsible_02_id.id != user.id):
                            lec_vals['th_assignment_state'] = 'recalled'

                    if is_resp_02:
                        lec_vals['th_responsible_02_id'] = manager.id if manager else False
                        other_responsibles_01 = [uid for uid in lecturer.th_responsible_01_ids.ids if uid != user.id]
                        if not other_responsibles_01:
                            lec_vals['th_assignment_state'] = 'recalled'

                    self.env['th.lpm3.recall.history'].sudo().create({
                        'th_lecturer_id': lecturer.id,
                        'th_assign_date': lecturer.th_assign_date or fields.Datetime.now(),
                        'th_previous_responsible': user.id,
                        'th_handover_user': manager.id if manager else False,
                        'th_recall_reason': 'employee_leave',
                        'th_note': self.th_note,
                        'th_recall_by': self.env.user.id,
                    })

                    lecturer.sudo().write(lec_vals)

                    # CHỈ thu hồi phiếu đề xuất cấp kho của CHÍNH nhân sự nghỉ việc này
                    user_requests = lecturer.th_request_ids.filtered(
                        lambda req: req.th_state_code == 'g3' and (req.th_proposer_id.id == user.id or req.create_uid.id == user.id)
                    )
                    if user_requests:
                        g4_level = self.env['th.lpm3.level'].search([('th_code', '=', 'g4'), ('th_program_type', '=', 'warehouse_request')], limit=1)
                        if g4_level:
                            user_requests.with_context(lpm3_workflow_write=True).write({'th_state_id': g4_level.id})

        elif self.th_recall_reason == 'contract_complete':
            if active_model in ('th.lpm3.long.opportunity', 'th.lpm3.short.opportunity'):
                active_ids = self.env.context.get('active_ids')
                if not active_ids:
                    return {'type': 'ir.actions.act_window_close'}
                opportunities = self.env[active_model].browse(active_ids)
                selected_lecturers = opportunities.mapped('th_lecturer_id')
            else:
                active_ids = self.env.context.get('active_ids')
                if not active_ids:
                    return {'type': 'ir.actions.act_window_close'}
                selected_lecturers = self.env['th.lpm3.lecturer'].browse(active_ids)
            
            if not selected_lecturers:
                raise ValidationError(_("Vui lòng chọn các cơ hội/giảng viên cần thu hồi!"))
                
            for lecturer in selected_lecturers:
                # Check long opportunities
                long_opps = self.env['th.lpm3.long.opportunity'].search([('th_lecturer_id', '=', lecturer.id)])
                for opp in long_opps:
                    if opp.th_level_code != 'gv10' and opp.th_level_state_id.name != 'Đóng':
                        raise ValidationError(_('Giảng viên %s có cơ hội dài hạn chưa hoàn thiện (Chưa đạt GV10). Vui lòng hoàn thiện tất cả các cơ hội trước khi thu hồi.') % lecturer.name)
                # Check short opportunities
                short_opps = self.env['th.lpm3.short.opportunity'].search([('th_lecturer_id', '=', lecturer.id)])
                for opp in short_opps:
                    if opp.th_level_code != 'gv9' and opp.th_level_state_id.name != 'Đóng':
                        raise ValidationError(_('Giảng viên %s có cơ hội ngắn hạn chưa hoàn thiện (Chưa đạt GV9). Vui lòng hoàn thiện tất cả các cơ hội trước khi thu hồi.') % lecturer.name)
            
            selected_lecturers._recall_assignments('contract_complete', handover_user=False, th_note=self.th_note)

        return {'type': 'ir.actions.act_window_close'}
