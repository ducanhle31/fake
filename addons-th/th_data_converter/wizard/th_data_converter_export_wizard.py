# -*- coding: utf-8 -*-
import base64
import io
import openpyxl
import xlsxwriter
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class ThDataConverterExportWizard(models.TransientModel):
    _name = 'th.data.converter.export.wizard'
    _description = 'Wizard xuất cấu hình Bộ chuyển đổi dữ liệu'

    file_data = fields.Binary(string='Tệp Excel', readonly=True)
    file_name = fields.Char(string='Tên tệp', readonly=True)

    def action_export_excel(self):
        """
        Khởi tạo và tạo tệp Excel chứa dữ liệu cấu hình chuẩn hóa để import sang môi trường khác.
        """
        self.ensure_one()
        active_model = self.env.context.get('active_model')
        active_id = self.env.context.get('active_id')
        
        if not active_model or not active_id:
            return False

        # Khởi tạo buffer và workbook
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        
        # Định nghĩa các định dạng header và cell để dễ đọc khi chỉnh sửa bằng tay
        formats = {
            'header': workbook.add_format({
                'font_name': 'Segoe UI',
                'font_size': 10,
                'bold': True,
                'font_color': '#ffffff',
                'bg_color': '#1F4E78',
                'align': 'center',
                'valign': 'vcenter',
                'border': 1,
                'border_color': '#BDC3C7',
            }),
            'cell_left': workbook.add_format({
                'font_name': 'Segoe UI',
                'font_size': 10,
                'align': 'left',
                'valign': 'vcenter',
                'border': 1,
                'border_color': '#ECF0F1',
            }),
            'cell_center': workbook.add_format({
                'font_name': 'Segoe UI',
                'font_size': 10,
                'align': 'center',
                'valign': 'vcenter',
                'border': 1,
                'border_color': '#ECF0F1',
            }),
        }

        # 1. Thu thập dữ liệu dựa vào nguồn xuất phát
        mappings = self.env['th.converter.mapping']
        converter_data = []
        file_name = ""

        if active_model == 'th.data.converter':
            converter = self.env['th.data.converter'].browse(active_id)
            file_name = f"Config_Converter_{converter.name.replace(' ', '_')}.xlsx"
            
            # Lưu thông tin bộ chuyển đổi tuần tự
            for line in converter.converter_line_ids.sorted(key=lambda l: (l.sequence, l.id)):
                converter_data.append({
                    'converter_name': converter.name,
                    'description': converter.th_description or '',
                    'line_sequence': line.sequence,
                    'mapping_name': line.mapping_id.name,
                })
                mappings |= line.mapping_id
        elif active_model == 'th.converter.mapping':
            mapping = self.env['th.converter.mapping'].browse(active_id)
            file_name = f"Config_Mapping_{mapping.name.replace(' ', '_')}.xlsx"
            mappings |= mapping

        # 2. Sheet 1: Converter (Chỉ tạo khi xuất từ th.data.converter)
        if converter_data:
            ws_converter = workbook.add_worksheet('Converter')
            ws_converter.set_column('A:A', 30)
            ws_converter.set_column('B:B', 30)
            ws_converter.set_column('C:C', 15)
            ws_converter.set_column('D:D', 30)
            
            headers = ['converter_name', 'description', 'line_sequence', 'mapping_name']
            for col_idx, header in enumerate(headers):
                ws_converter.write(0, col_idx, header, formats['header'])
            
            for row_idx, row_data in enumerate(converter_data, start=1):
                ws_converter.write(row_idx, 0, row_data['converter_name'], formats['cell_left'])
                ws_converter.write(row_idx, 1, row_data['description'], formats['cell_left'])
                ws_converter.write(row_idx, 2, row_data['line_sequence'], formats['cell_center'])
                ws_converter.write(row_idx, 3, row_data['mapping_name'], formats['cell_left'])

        # 3. Sheet 2: Mappings
        ws_mappings = workbook.add_worksheet('Mappings')
        ws_mappings.set_column('A:A', 30)
        ws_mappings.set_column('B:B', 25)
        ws_mappings.set_column('C:C', 25)
        ws_mappings.set_column('D:D', 12)
        ws_mappings.set_column('E:E', 15)
        ws_mappings.set_column('F:F', 15)
        ws_mappings.set_column('G:G', 12)
        ws_mappings.set_column('H:H', 30)
        ws_mappings.set_column('I:I', 30)
        
        mapping_headers = [
            'mapping_name', 'source_model', 'target_model', 'batch_size',
            'sync_only_new', 'limit_records', 'start_offset', 'domain_filter', 'description'
        ]
        for col_idx, header in enumerate(mapping_headers):
            ws_mappings.write(0, col_idx, header, formats['header'])
            
        for row_idx, mapping in enumerate(mappings, start=1):
            ws_mappings.write(row_idx, 0, mapping.name, formats['cell_left'])
            ws_mappings.write(row_idx, 1, mapping.th_source_model_id.model, formats['cell_left'])
            ws_mappings.write(row_idx, 2, mapping.th_target_model_id.model, formats['cell_left'])
            ws_mappings.write(row_idx, 3, mapping.th_batch_size, formats['cell_center'])
            ws_mappings.write(row_idx, 4, 'TRUE' if mapping.th_sync_only_new else 'FALSE', formats['cell_center'])
            ws_mappings.write(row_idx, 5, mapping.th_limit_run_records, formats['cell_center'])
            ws_mappings.write(row_idx, 6, mapping.th_start_offset, formats['cell_center'])
            ws_mappings.write(row_idx, 7, mapping.th_domain_filter or '', formats['cell_left'])
            ws_mappings.write(row_idx, 8, mapping.th_description or '', formats['cell_left'])

        # 4. Sheet 3: Field_Maps
        ws_field_maps = workbook.add_worksheet('Field_Maps')
        ws_field_maps.set_column('A:A', 30)
        ws_field_maps.set_column('B:B', 10)
        ws_field_maps.set_column('C:C', 25)
        ws_field_maps.set_column('D:D', 25)
        ws_field_maps.set_column('E:E', 20)
        ws_field_maps.set_column('F:F', 20)
        ws_field_maps.set_column('G:G', 15)  # parent_m2m_mode
        ws_field_maps.set_column('H:H', 12)  # parent_is_required
        ws_field_maps.set_column('I:I', 25)  # parent_notes
        ws_field_maps.set_column('J:J', 10)  # child_sequence
        ws_field_maps.set_column('K:K', 25)  # child_target_field
        ws_field_maps.set_column('L:L', 25)  # child_source_field
        ws_field_maps.set_column('M:M', 20)  # child_default_value
        ws_field_maps.set_column('N:N', 20)  # child_m2o_match_field
        ws_field_maps.set_column('O:O', 12)  # child_is_required

        field_map_headers = [
            'mapping_name', 'sequence', 'parent_target_field', 'parent_source_field',
            'parent_default_value', 'parent_m2o_match_field', 'parent_m2m_mode', 'parent_is_required', 'parent_notes',
            'child_sequence', 'child_target_field', 'child_source_field',
            'child_default_value', 'child_m2o_match_field', 'child_is_required'
        ]
        for col_idx, header in enumerate(field_map_headers):
            ws_field_maps.write(0, col_idx, header, formats['header'])

        row_idx = 1
        for mapping in mappings:
            for field_map in mapping.th_field_map_ids.sorted(key=lambda f: (f.sequence, f.id)):
                # Dữ liệu cha cơ bản
                parent_data = {
                    'mapping_name': mapping.name,
                    'sequence': field_map.sequence,
                    'parent_target_field': field_map.th_target_field_id.name,
                    'parent_source_field': field_map.th_source_field_id.name if field_map.th_source_field_id else '',
                    'parent_default_value': field_map.th_default_value or '',
                    'parent_m2o_match_field': field_map.th_m2o_match_field or '',
                    'parent_m2m_mode': field_map.th_m2m_mode or 'direct',
                    'parent_is_required': 'TRUE' if field_map.th_is_required else 'FALSE',
                    'parent_notes': field_map.th_notes or '',
                }

                # Nếu trường này có trường con, ghi các dòng con kèm dữ liệu cha
                if field_map.th_child_field_map_ids and field_map.th_target_field_type in ('one2many', 'many2many'):
                    for child in field_map.th_child_field_map_ids.sorted(key=lambda c: (c.sequence, c.id)):
                        ws_field_maps.write(row_idx, 0, parent_data['mapping_name'], formats['cell_left'])
                        ws_field_maps.write(row_idx, 1, parent_data['sequence'], formats['cell_center'])
                        ws_field_maps.write(row_idx, 2, parent_data['parent_target_field'], formats['cell_left'])
                        ws_field_maps.write(row_idx, 3, parent_data['parent_source_field'], formats['cell_left'])
                        ws_field_maps.write(row_idx, 4, parent_data['parent_default_value'], formats['cell_left'])
                        ws_field_maps.write(row_idx, 5, parent_data['parent_m2o_match_field'], formats['cell_left'])
                        ws_field_maps.write(row_idx, 6, parent_data['parent_m2m_mode'], formats['cell_left'])
                        ws_field_maps.write(row_idx, 7, parent_data['parent_is_required'], formats['cell_center'])
                        ws_field_maps.write(row_idx, 8, parent_data['parent_notes'], formats['cell_left'])
                        
                        ws_field_maps.write(row_idx, 9, child.sequence, formats['cell_center'])
                        ws_field_maps.write(row_idx, 10, child.th_target_field_id.name, formats['cell_left'])
                        ws_field_maps.write(row_idx, 11, child.th_source_field_id.name if child.th_source_field_id else '', formats['cell_left'])
                        ws_field_maps.write(row_idx, 12, child.th_default_value or '', formats['cell_left'])
                        ws_field_maps.write(row_idx, 13, child.th_m2o_match_field or '', formats['cell_left'])
                        ws_field_maps.write(row_idx, 14, 'TRUE' if child.th_is_required else 'FALSE', formats['cell_center'])
                        row_idx += 1
                else:
                    # Ghi dòng cha đơn thuần (không có cấu hình con)
                    ws_field_maps.write(row_idx, 0, parent_data['mapping_name'], formats['cell_left'])
                    ws_field_maps.write(row_idx, 1, parent_data['sequence'], formats['cell_center'])
                    ws_field_maps.write(row_idx, 2, parent_data['parent_target_field'], formats['cell_left'])
                    ws_field_maps.write(row_idx, 3, parent_data['parent_source_field'], formats['cell_left'])
                    ws_field_maps.write(row_idx, 4, parent_data['parent_default_value'], formats['cell_left'])
                    ws_field_maps.write(row_idx, 5, parent_data['parent_m2o_match_field'], formats['cell_left'])
                    ws_field_maps.write(row_idx, 6, parent_data['parent_m2m_mode'], formats['cell_left'])
                    ws_field_maps.write(row_idx, 7, parent_data['parent_is_required'], formats['cell_center'])
                    ws_field_maps.write(row_idx, 8, parent_data['parent_notes'], formats['cell_left'])
                    
                    # Các cột con để trống
                    for col_c in range(9, 15):
                        ws_field_maps.write(row_idx, col_c, '', formats['cell_left'])
                    row_idx += 1

        workbook.close()
        output.seek(0)
        
        file_data = base64.b64encode(output.read())
        output.close()
        
        self.write({
            'file_data': file_data,
            'file_name': file_name
        })
        
        return {
            'name': _('Xuất cấu hình Excel'),
            'type': 'ir.actions.act_window',
            'res_model': 'th.data.converter.export.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }


class ThDataConverterImportWizard(models.TransientModel):
    _name = 'th.data.converter.import.wizard'
    _description = 'Wizard nhập cấu hình Bộ chuyển đổi dữ liệu từ Excel'

    file_data = fields.Binary(string='Tệp Excel cấu hình', required=True)
    file_name = fields.Char(string='Tên tệp')

    def action_import_excel(self):
        """
        Đọc và phân tích file Excel cấu hình để tự động import/cập nhật mappings và bộ chuyển đổi.
        """
        self.ensure_one()
        if not self.file_data:
            raise ValidationError(_('Vui lòng chọn tệp Excel cấu hình trước khi nhập.'))
            
        try:
            # Load file excel bằng openpyxl
            excel_data = base64.b64decode(self.file_data)
            wb = openpyxl.load_workbook(io.BytesIO(excel_data), data_only=True)
        except Exception as e:
            raise ValidationError(_('Tệp Excel không hợp lệ hoặc bị lỗi định dạng: %s') % str(e))

        sheet_names = wb.sheetnames
        if 'Mappings' not in sheet_names or 'Field_Maps' not in sheet_names:
            raise ValidationError(_('Tệp Excel không hợp lệ. Phải chứa ít nhất 2 sheet: "Mappings" và "Field_Maps".'))

        IrModel = self.env['ir.model']
        IrModelFields = self.env['ir.model.fields']
        MappingModel = self.env['th.converter.mapping']
        
        # 1. Parse Sheet "Mappings"
        ws_mappings = wb['Mappings']
        mappings_by_name = {}
        
        # Đọc tiêu đề để xác định index cột
        headers_mapping = [cell.value for cell in ws_mappings[1]]
        try:
            col_map_name = headers_mapping.index('mapping_name')
            col_src_model = headers_mapping.index('source_model')
            col_tgt_model = headers_mapping.index('target_model')
            col_batch_size = headers_mapping.index('batch_size')
            col_sync_only_new = headers_mapping.index('sync_only_new')
            col_limit_records = headers_mapping.index('limit_records')
            col_start_offset = headers_mapping.index('start_offset')
            col_domain_filter = headers_mapping.index('domain_filter')
            col_description = headers_mapping.index('description')
        except ValueError as e:
            raise ValidationError(_('Thiếu cột bắt buộc trong sheet Mappings: %s') % str(e))

        # Duyệt qua các dòng dữ liệu (từ dòng 2)
        for row in list(ws_mappings.iter_rows(min_row=2, values_only=True)):
            if not row or not row[col_map_name]:
                continue
                
            mapping_name = str(row[col_map_name]).strip()
            source_model_name = str(row[col_src_model]).strip() if row[col_src_model] else ''
            target_model_name = str(row[col_tgt_model]).strip() if row[col_tgt_model] else ''
            
            if not source_model_name or not target_model_name:
                raise ValidationError(_('Dòng cấu hình mapping "%s" thiếu Model nguồn hoặc Model đích.') % mapping_name)
            
            # Tìm model nguồn và đích trong hệ thống mới
            source_model = IrModel.search([('model', '=', source_model_name)], limit=1)
            target_model = IrModel.search([('model', '=', target_model_name)], limit=1)
            
            if not source_model:
                raise ValidationError(_('Không tìm thấy Model nguồn "%s" trên hệ thống. Vui lòng cài đặt module liên quan.') % source_model_name)
            if not target_model:
                raise ValidationError(_('Không tìm thấy Model đích "%s" trên hệ thống. Vui lòng cài đặt module liên quan.') % target_model_name)
                
            # Chuẩn bị dữ liệu để ghi
            mapping_vals = {
                'name': mapping_name,
                'th_source_model_id': source_model.id,
                'th_target_model_id': target_model.id,
                'th_batch_size': int(row[col_batch_size]) if row[col_batch_size] is not None else 100,
                'th_sync_only_new': str(row[col_sync_only_new]).upper() in ('TRUE', '1', 'YES'),
                'th_limit_run_records': int(row[col_limit_records]) if row[col_limit_records] is not None else 0,
                'th_start_offset': int(row[col_start_offset]) if row[col_start_offset] is not None else 0,
                'th_domain_filter': str(row[col_domain_filter]).strip() if row[col_domain_filter] else False,
                'th_description': str(row[col_description]).strip() if row[col_description] else False,
            }
            
            # Tìm kiếm xem mapping đã tồn tại chưa để cập nhật hoặc tạo mới
            mapping_rec = MappingModel.search([('name', '=', mapping_name)], limit=1)
            if mapping_rec:
                mapping_rec.write(mapping_vals)
            else:
                mapping_rec = MappingModel.create(mapping_vals)
                
            mappings_by_name[mapping_name] = mapping_rec

        # 2. Parse Sheet "Field_Maps"
        ws_field_maps = wb['Field_Maps']
        headers_field = [cell.value for cell in ws_field_maps[1]]
        try:
            col_fm_map_name = headers_field.index('mapping_name')
            col_fm_sequence = headers_field.index('sequence')
            col_fm_parent_target = headers_field.index('parent_target_field')
            col_fm_parent_source = headers_field.index('parent_source_field')
            col_fm_parent_default = headers_field.index('parent_default_value')
            col_fm_parent_m2o = headers_field.index('parent_m2o_match_field')
            col_fm_parent_m2m = headers_field.index('parent_m2m_mode')
            col_fm_parent_req = headers_field.index('parent_is_required')
            col_fm_parent_notes = headers_field.index('parent_notes')
            
            col_fm_child_seq = headers_field.index('child_sequence')
            col_fm_child_target = headers_field.index('child_target_field')
            col_fm_child_source = headers_field.index('child_source_field')
            col_fm_child_default = headers_field.index('child_default_value')
            col_fm_child_m2o = headers_field.index('child_m2o_match_field')
            col_fm_child_req = headers_field.index('child_is_required')
        except ValueError as e:
            raise ValidationError(_('Thiếu cột bắt buộc trong sheet Field_Maps: %s') % str(e))

        # Đầu tiên, xóa toàn bộ field map cũ của các mapping có tên trong file để ghi đè sạch sẽ
        imported_mapping_names = set()
        for row in list(ws_field_maps.iter_rows(min_row=2, values_only=True)):
            if row and row[col_fm_map_name]:
                imported_mapping_names.add(str(row[col_fm_map_name]).strip())
                
        for m_name in imported_mapping_names:
            m_rec = mappings_by_name.get(m_name) or MappingModel.search([('name', '=', m_name)], limit=1)
            if m_rec:
                # Xóa các dòng cũ
                m_rec.th_field_map_ids.unlink()
                if m_name not in mappings_by_name:
                    mappings_by_name[m_name] = m_rec

        # Lưu thông tin tạm thời để tránh tạo trùng field map cha trong một lượt mapping
        # Key: (mapping_id, parent_target_field_name) -> field_map_record
        parent_field_maps = {}

        for row in list(ws_field_maps.iter_rows(min_row=2, values_only=True)):
            if not row or not row[col_fm_map_name] or not row[col_fm_parent_target]:
                continue
                
            mapping_name = str(row[col_fm_map_name]).strip()
            parent_target_name = str(row[col_fm_parent_target]).strip()
            parent_source_name = str(row[col_fm_parent_source]).strip() if row[col_fm_parent_source] else ''
            
            mapping_rec = mappings_by_name.get(mapping_name)
            if not mapping_rec:
                # Bỏ qua nếu mapping không tồn tại (không có trong sheet Mappings)
                continue

            # Tìm trường đích cha trong Odoo
            parent_target_field = IrModelFields.search([
                ('model_id', '=', mapping_rec.th_target_model_id.id),
                ('name', '=', parent_target_name)
            ], limit=1)
            if not parent_target_field:
                raise ValidationError(_(
                    'Không tìm thấy Trường đích "%s" thuộc model "%s" trên hệ thống mới.'
                ) % (parent_target_name, mapping_rec.th_target_model_id.model))
                
            # Tìm trường nguồn cha
            parent_source_field = False
            if parent_source_name:
                parent_source_field = IrModelFields.search([
                    ('model_id', '=', mapping_rec.th_source_model_id.id),
                    ('name', '=', parent_source_name)
                ], limit=1)

            # Lấy hoặc tạo mới Field Map cha
            key = (mapping_rec.id, parent_target_name)
            field_map_rec = parent_field_maps.get(key)
            
            if not field_map_rec:
                # Tạo mới field map cha
                field_map_vals = {
                    'mapping_id': mapping_rec.id,
                    'sequence': int(row[col_fm_sequence]) if row[col_fm_sequence] is not None else 10,
                    'th_target_field_id': parent_target_field.id,
                    'th_source_field_id': parent_source_field.id if parent_source_field else False,
                    'th_default_value': str(row[col_fm_parent_default]).strip() if row[col_fm_parent_default] else False,
                    'th_m2o_match_field': str(row[col_fm_parent_m2o]).strip() if row[col_fm_parent_m2o] else False,
                    'th_m2m_mode': str(row[col_fm_parent_m2m]).strip() if row[col_fm_parent_m2m] else 'direct',
                    'th_is_required': str(row[col_fm_parent_req]).upper() in ('TRUE', '1', 'YES'),
                    'th_notes': str(row[col_fm_parent_notes]).strip() if row[col_fm_parent_notes] else False,
                }
                field_map_rec = self.env['th.converter.field_map'].create(field_map_vals)
                parent_field_maps[key] = field_map_rec

            # Nếu dòng này chứa cấu hình con, tạo bản ghi con
            child_target_name = str(row[col_fm_child_target]).strip() if row[col_fm_child_target] else ''
            child_source_name = str(row[col_fm_child_source]).strip() if row[col_fm_child_source] else ''
            
            if child_target_name:
                # Cần comodel của trường đích và nguồn để tìm trường con tương ứng
                if not field_map_rec.th_target_comodel_id:
                    raise ValidationError(_(
                        'Trường cha "%s" kiểu "%s" không có comodel đích để ánh xạ trường con.'
                    ) % (parent_target_name, field_map_rec.th_target_field_type))
                    
                # Tìm trường đích con
                child_target_field = IrModelFields.search([
                    ('model_id', '=', field_map_rec.th_target_comodel_id.id),
                    ('name', '=', child_target_name)
                ], limit=1)
                if not child_target_field:
                    raise ValidationError(_(
                        'Không tìm thấy Trường đích con "%s" thuộc model con "%s" trên hệ thống.'
                    ) % (child_target_name, field_map_rec.th_target_comodel_id.model))

                # Tìm trường nguồn con
                child_source_field = False
                if child_source_name and field_map_rec.th_source_comodel_id:
                    child_source_field = IrModelFields.search([
                        ('model_id', '=', field_map_rec.th_source_comodel_id.id),
                        ('name', '=', child_source_name)
                    ], limit=1)

                # Tạo mới Child Field Map con
                child_vals = {
                    'parent_field_map_id': field_map_rec.id,
                    'sequence': int(row[col_fm_child_seq]) if row[col_fm_child_seq] is not None else 10,
                    'th_target_field_id': child_target_field.id,
                    'th_source_field_id': child_source_field.id if child_source_field else False,
                    'th_default_value': str(row[col_fm_child_default]).strip() if row[col_fm_child_default] else False,
                    'th_m2o_match_field': str(row[col_fm_child_m2o]).strip() if row[col_fm_child_m2o] else False,
                    'th_is_required': str(row[col_fm_child_req]).upper() in ('TRUE', '1', 'YES'),
                }
                self.env['th.converter.child_field_map'].create(child_vals)

        # 3. Parse Sheet "Converter" (nếu tồn tại)
        if 'Converter' in sheet_names:
            ws_converter = wb['Converter']
            headers_conv = [cell.value for cell in ws_converter[1]]
            try:
                col_c_name = headers_conv.index('converter_name')
                col_c_desc = headers_conv.index('description')
                col_c_seq = headers_conv.index('line_sequence')
                col_c_map_name = headers_conv.index('mapping_name')
            except ValueError as e:
                raise ValidationError(_('Thiếu cột bắt buộc trong sheet Converter: %s') % str(e))

            converters_by_name = {}
            for row in list(ws_converter.iter_rows(min_row=2, values_only=True)):
                if not row or not row[col_c_name]:
                    continue
                    
                conv_name = str(row[col_c_name]).strip()
                conv_desc = str(row[col_c_desc]).strip() if row[col_c_desc] else ''
                line_seq = int(row[col_c_seq]) if row[col_c_seq] is not None else 10
                map_name = str(row[col_c_map_name]).strip()

                # Tìm hoặc tạo Bộ chuyển đổi tuần tự
                converter_rec = converters_by_name.get(conv_name)
                if not converter_rec:
                    converter_rec = self.env['th.data.converter'].search([('name', '=', conv_name)], limit=1)
                    if converter_rec:
                        converter_rec.write({
                            'th_description': conv_desc,
                        })
                        # Xóa các dòng cấu hình cũ để ghi đè sạch sẽ
                        converter_rec.converter_line_ids.unlink()
                    else:
                        converter_rec = self.env['th.data.converter'].create({
                            'name': conv_name,
                            'th_description': conv_desc,
                        })
                    converters_by_name[conv_name] = converter_rec

                # Tìm mapping tương ứng để tạo dòng liên kết tuần tự
                mapping_rec = mappings_by_name.get(map_name) or MappingModel.search([('name', '=', map_name)], limit=1)
                if not mapping_rec:
                    raise ValidationError(_(
                        'Không tìm thấy Cấu hình mapping "%s" được khai báo trong Bộ chuyển đổi tuần tự.'
                    ) % map_name)

                # Tạo dòng tuần tự
                self.env['th.data.converter.line'].create({
                    'converter_id': converter_rec.id,
                    'mapping_id': mapping_rec.id,
                    'sequence': line_seq,
                    'th_state': 'draft',
                })

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'message': _('Nhập cấu hình từ tệp Excel hoàn tất thành công!'),
                'type': 'success',
                'sticky': False,
            },
        }
