from odoo import api, fields, models, _
from odoo.exceptions import UserError
import base64
import io
from datetime import timedelta
import logging
_logger = logging.getLogger(__name__)

try:
    import xlsxwriter
except ImportError:
    xlsxwriter = None

class ThLpm3ReportLongOpportunityWizard(models.TransientModel):
    _name = 'th.lpm3.report.long.opportunity.wizard'
    _description = 'Báo cáo cơ hội GV dài hạn'

    date_from = fields.Date(string='Từ ngày', required=True, default=fields.Date.context_today)
    date_to = fields.Date(string='Đến ngày', required=True, default=fields.Date.context_today)
    origin_ids = fields.Many2many('th.origin', relation='th_lpm3_rpt_long_opp_origin_rel', string='Đơn vị sử dụng')
    available_origin_ids = fields.Many2many('th.origin', relation='th_lpm3_rpt_long_opp_avail_origin_rel')
    
    @api.model
    def default_get(self, fields_list):
        res = super(ThLpm3ReportLongOpportunityWizard, self).default_get(fields_list)
        opps = self.env['th.lpm3.long.opportunity'].search([('th_origin_id', '!=', False)])
        res['available_origin_ids'] = [(6, 0, opps.mapped('th_origin_id').ids)]
        return res

    file_data = fields.Binary('File báo cáo', readonly=True)
    file_name = fields.Char('Tên file', readonly=True)

    def _get_level_structure(self):
        levels = self.env['th.lpm3.level'].search([('th_program_type', '=', 'long')], order='sequence, id')
        structure = []
        for level in levels:
            states = []
            level_states = self.env['th.lpm3.level.state'].search([('th_level_id', '=', level.id)], order='sequence, id')
            for ls in level_states:
                states.append(ls.name)
            
            unique_states = []
            for state in states:
                if state not in unique_states:
                    unique_states.append(state)
                    
            structure.append((level.name.upper(), unique_states))
        return structure

    def action_export_excel(self):
        if not xlsxwriter:
            raise UserError(_("Thư viện xlsxwriter chưa được cài đặt."))

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        
        # Formats
        title_format = workbook.add_format({
            'bold': True, 'align': 'left', 'valign': 'vcenter',
            'border': 0, 'font_size': 12
        })
        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#F4B084', 'border': 1, 'text_wrap': True
        })
        cell_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        text_format = workbook.add_format({'align': 'center', 'valign': 'vcenter', 'border': 1})
        total_level_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#D9E1F2', 'border': 1
        })
        total_bottom_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'bg_color': '#F4B084', 'border': 1
        })

        sheet = workbook.add_worksheet('Báo cáo')
        
        # Query Data
        domain = [('create_date', '>=', self.date_from), ('create_date', '<', self.date_to + timedelta(days=1))]
        if self.origin_ids:
            domain.append(('th_origin_id', 'in', self.origin_ids.ids))
        opportunities = self.env['th.lpm3.long.opportunity'].search(domain)
        
        # Lấy TẤT CẢ nhân sự đã từng phụ trách để tạo cột (cố định danh sách nhân sự)
        all_users_set = set()
        has_unassigned = False
        for o in opportunities:
            if o.th_responsible_01_id:
                all_users_set.add(o.th_responsible_01_id.name)
            else:
                has_unassigned = True
        user_names = sorted(list(all_users_set))
        if has_unassigned:
            user_names.append('Chưa phân bổ')
        
        # Lấy danh sách Đơn vị sử dụng trong khoảng thời gian
        programs_set = set()
        for opp in opportunities:
            if opp.th_origin_id:
                prog = opp.th_origin_id.th_code or opp.th_origin_id.name
                programs_set.add(prog)
            else:
                programs_set.add('Không có đơn vị sử dụng')
                
        programs = sorted(list(programs_set))
        if not programs:
            programs = ['Không có đơn vị sử dụng']

        # Setup Headers
        sheet.merge_range(0, 0, 0, 2 + len(user_names), 'Báo cáo trạng thái chi tiết theo level của đơn vị sử dụng và nhân sự phụ trách - Cơ hội dài hạn', title_format)
        sheet.set_row(0, 20)
        
        headers = ['Viết tắt của ĐVSD', 'Level', 'Trạng thái level'] + user_names + ['Tổng']
        for i, header in enumerate(headers):
            sheet.write(1, i, header, header_format)
            if i == 0:
                sheet.set_column(i, i, 15)
            elif i == 1:
                sheet.set_column(i, i, 10)
            elif i == 2:
                sheet.set_column(i, i, 25)
            else:
                sheet.set_column(i, i, 15)
        sheet.set_row(1, 40)
        
        level_structure = self._get_level_structure()
        
        # Process Data
        stats = {}
        for prog in programs:
            stats[prog] = {}
            for level_name, states in level_structure:
                stats[prog][level_name] = {}
                for state in states:
                    stats[prog][level_name][state] = {u: 0 for u in user_names}
                stats[prog][level_name][f'Tổng {level_name}'] = {u: 0 for u in user_names}

        for opp in opportunities:
            prog = (opp.th_origin_id.th_code or opp.th_origin_id.name) if opp.th_origin_id else 'Không có đơn vị sử dụng'
            user_name = opp.th_responsible_01_id.name if opp.th_responsible_01_id else 'Chưa phân bổ'
            
            if prog not in stats:
                _logger.warning(f"OPP {opp.id} SKIPPED: prog '{prog}' not in stats")
                continue
                
            level_name = opp.th_level_id.name.upper() if opp.th_level_id else None
            
            if not level_name or level_name not in stats[prog]:
                _logger.warning(f"OPP {opp.id} SKIPPED: level '{level_name}' not in stats[{prog}]")
                continue
                
            level_state = opp.th_level_state_id.name if opp.th_level_state_id else ''
            
            # Match state
            matched_state = None
            for state in [s for s in stats[prog][level_name].keys() if not s.startswith('Tổng')]:
                if level_state and state.lower() == level_state.lower():
                    matched_state = state
                    break
            
            if matched_state:
                stats[prog][level_name][matched_state][user_name] += 1
            else:
                _logger.warning(f"OPP {opp.id} MISMATCH STATE: opp state '{level_state}' did not match any in {list(stats[prog][level_name].keys())}")
                
            stats[prog][level_name][f'Tổng {level_name}'][user_name] += 1
            _logger.info(f"OPP {opp.id} COUNTED: user={user_name}, prog={prog}, level={level_name}, state={matched_state}")

        # Write Data
        row = 2
        grand_total_users = {u: 0 for u in user_names}
        grand_total_all = 0
        
        for prog in programs:
            start_origin_row = row
            for level_name, states in level_structure:
                start_level_row = row
                
                # Write individual states
                for state in states:
                    sheet.write(row, 2, state, text_format)
                    row_total = 0
                    for i, u in enumerate(user_names):
                        count = stats[prog][level_name][state][u]
                        sheet.write(row, 3 + i, count, cell_format)
                        row_total += count
                    sheet.write(row, 3 + len(user_names), row_total, cell_format)
                    row += 1
                
                # Write Tổng Level
                tong_label = f'Tổng {level_name}'
                sheet.write(row, 2, tong_label, total_level_format)
                row_total = 0
                for i, u in enumerate(user_names):
                    count = stats[prog][level_name][tong_label][u]
                    sheet.write(row, 3 + i, count, total_level_format)
                    row_total += count
                    grand_total_users[u] += count
                sheet.write(row, 3 + len(user_names), row_total, total_level_format)
                grand_total_all += row_total
                
                # Merge Level column
                if row > start_level_row:
                    sheet.merge_range(start_level_row, 1, row, 1, level_name, text_format)
                else:
                    sheet.write(start_level_row, 1, level_name, text_format)
                
                row += 1
                
            # Merge Program column
            if row - 1 > start_origin_row:
                sheet.merge_range(start_origin_row, 0, row - 1, 0, prog, text_format)
            else:
                sheet.write(start_origin_row, 0, prog, text_format)
                
        # Write Tổng cộng row
        sheet.write(row, 0, '', total_bottom_format)
        sheet.write(row, 1, '', total_bottom_format)
        sheet.write(row, 2, 'Tổng cộng', total_bottom_format)
        for i, u in enumerate(user_names):
            sheet.write(row, 3 + i, grand_total_users[u], total_bottom_format)
        sheet.write(row, 3 + len(user_names), grand_total_all, total_bottom_format)

        workbook.close()
        output.seek(0)
        
        file_name = f'Bao_cao_CH_dai_han_{self.date_from}_{self.date_to}.xlsx'
        self.write({
            'file_data': base64.b64encode(output.read()),
            'file_name': file_name,
        })
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'th.lpm3.report.long.opportunity.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
