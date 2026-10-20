# -*- coding: utf-8 -*-
import re
from odoo import models, fields, api, _

class CustomerLookupWizard(models.TransientModel):
    _name = 'th.customer.lookup.wizard'
    _description = 'Tìm Kiếm Khách Hàng'

    phone_search = fields.Char(string='Số điện thoại tra cứu', required=True)
    major_id = fields.Many2one('th.major', string='Ngành học')
    partner_id = fields.Many2one('res.partner', string='Khách hàng', readonly=True)
    partner_name = fields.Char(string='Tên khách hàng', readonly=True)
    partner_code = fields.Char(string='Mã khách hàng', readonly=True)
    partner_phone = fields.Char(string='Số điện thoại chính', readonly=True)
    partner_email = fields.Char(string='Email', readonly=True)

    unified_line_ids = fields.One2many('th.customer.lookup.unified.line', 'wizard_id', string='Bảng Thống kê Tổng hợp (CRM / APM / SRM)')
    crm_line_ids = fields.One2many('th.customer.lookup.crm.line', 'wizard_id', string='Thông tin CRM (Tư vấn tuyển sinh)')
    apm_line_ids = fields.One2many('th.customer.lookup.apm.line', 'wizard_id', string='Thông tin APM (Sau khi chốt)')
    srm_line_ids = fields.One2many('th.customer.lookup.srm.line', 'wizard_id', string='Thông tin SRM (Chăm sóc sinh viên)')

    total_crm_count = fields.Integer(string='Số lượng Cơ hội CRM', compute='_compute_counts')
    total_apm_count = fields.Integer(string='Số lượng Hồ sơ APM', compute='_compute_counts')
    total_srm_count = fields.Integer(string='Số lượng Phiếu SRM', compute='_compute_counts')
    has_no_result = fields.Boolean(string='Không có kết quả', compute='_compute_counts')

    @api.depends('crm_line_ids', 'apm_line_ids', 'srm_line_ids', 'partner_phone')
    def _compute_counts(self):
        for rec in self:
            rec.total_crm_count = len(rec.crm_line_ids)
            rec.total_apm_count = len(rec.apm_line_ids)
            rec.total_srm_count = len(rec.srm_line_ids)
            rec.has_no_result = bool(rec.partner_phone) and (rec.total_crm_count == 0 and rec.total_apm_count == 0 and rec.total_srm_count == 0)

    def name_get(self):
        result = []
        for rec in self:
            display_name = _("Tìm Kiếm Khách Hàng")
            result.append((rec.id, display_name))
        return result

    def _reopen_wizard(self):
        """Hàm phụ trợ reload dữ liệu tại chỗ sau khi tra cứu, không mở thêm popup."""
        return False

    def action_search_customer(self):
        self.ensure_one()
        if not self.phone_search:
            return self._reopen_wizard()
        raw_phone = self.phone_search.strip()
        clean_phone = re.sub(r'\D', '', raw_phone)
        if not clean_phone:
            return self._reopen_wizard()

        # Sinh tập hợp các biến thể số điện thoại để query tối ưu B-Tree Index
        variants_set = {raw_phone, clean_phone}
        if clean_phone.startswith('84'):
            core_num = clean_phone[2:]
            variants_set.update([f'0{core_num}', core_num, f'+84{core_num}', f'+84 {core_num}'])
        elif clean_phone.startswith('0'):
            core_num = clean_phone[1:]
            variants_set.update([f'84{core_num}', core_num, f'+84{core_num}', f'+84 {core_num}'])
        else:
            variants_set.update([f'0{clean_phone}', f'84{clean_phone}', f'+84{clean_phone}'])


        phones = tuple(p for p in variants_set if p)
        has_major = bool(self.major_id)
        major_ids = tuple()
        if has_major:
            clean_major_name = self.major_id.name.strip() if self.major_id.name else ''
            same_majors = self.env['th.major'].sudo().search([
                ('name', '=ilike', clean_major_name)
            ])
            major_ids = tuple(same_majors.ids) if same_majors else (self.major_id.id,)

        # Tra cứu siêu tốc gom 5 phân hệ (res.partner, CRM, APM, SRM Học phí, SRM Học tập) vào 1 câu lệnh SQL duy nhất
        single_query = """
            WITH matched_partners AS (
                SELECT id, name, phone, mobile, email
                FROM res_partner
                WHERE phone IN %(phones)s 
                   OR mobile IN %(phones)s
                ORDER BY id DESC
                LIMIT 5
            )
            -- 1. Dòng thông tin Partner chính
            (
                SELECT 
                    'partner'::text AS source_type,
                    'partner'::text AS module_type,
                    mp.id AS record_id,
                    ''::text AS record_code,
                    mp.name::text AS partner_name,
                    mp.id AS partner_id,
                    COALESCE(mp.phone, mp.mobile, '')::text AS partner_phone,
                    COALESCE(mp.email, '')::text AS partner_email,
                    NULL::integer AS consultant_id,
                    ''::text AS consultant_phone,
                    NULL::integer AS team_manager_id,
                    ''::text AS manager_name,
                    ''::text AS manager_phone,
                    ''::text AS team_or_class,
                    ''::text AS university_display,
                    NULL::integer AS major_id,
                    ARRAY[]::integer[] AS product_ids,
                    ''::text AS product_or_major,
                    ''::text AS status_display
                FROM matched_partners mp
            )
            UNION ALL
            -- 2. Dữ liệu CRM Tuyển sinh
            (
                SELECT 
                    'crm'::text AS source_type,
                    'crm'::text AS module_type,
                    l.id AS record_id,
                    COALESCE(l.name_id_sequence, l.name, '')::text AS record_code,
                    COALESCE(p.name, l.contact_name, '')::text AS partner_name,
                    l.partner_id AS partner_id,
                    ''::text AS partner_phone,
                    ''::text AS partner_email,
                    l.user_id AS consultant_id,
                    COALESCE(emp_u.work_phone, emp_u.mobile_phone, part_u.phone, part_u.mobile, '')::text AS consultant_phone,
                    u_mgr.id AS team_manager_id,
                    COALESCE(mgr.name, tm_p.name, '')::text AS manager_name,
                    COALESCE(mgr.work_phone, mgr.mobile_phone, tm_emp.work_phone, tm_emp.mobile_phone, tm_p.phone, tm_p.mobile, '')::text AS manager_phone,
                    COALESCE(t.name->>'vi_VN', t.name->>'en_US', t.name::text, '')::text AS team_or_class,
                    COALESCE(o.name, '')::text AS university_display,
                    l.th_major_id AS major_id,
                    ARRAY[]::integer[] AS product_ids,
                    COALESCE(m.name, '')::text AS product_or_major,
                    COALESCE(st.name->>'vi_VN', st.name->>'en_US', st.name::text, '')::text AS status_display
                FROM crm_lead l
                LEFT JOIN res_partner p ON l.partner_id = p.id
                LEFT JOIN res_users u ON l.user_id = u.id
                LEFT JOIN res_partner part_u ON u.partner_id = part_u.id
                LEFT JOIN hr_employee emp_u ON emp_u.user_id = u.id AND emp_u.active = true
                LEFT JOIN hr_employee mgr ON emp_u.parent_id = mgr.id AND mgr.active = true
                LEFT JOIN res_users u_mgr ON mgr.user_id = u_mgr.id
                LEFT JOIN crm_team t ON l.team_id = t.id
                LEFT JOIN res_users tm_u ON t.user_id = tm_u.id
                LEFT JOIN res_partner tm_p ON tm_u.partner_id = tm_p.id
                LEFT JOIN hr_employee tm_emp ON tm_emp.user_id = tm_u.id AND tm_emp.active = true
                LEFT JOIN th_origin o ON l.th_origin_id = o.id
                LEFT JOIN th_major m ON l.th_major_id = m.id
                LEFT JOIN crm_stage st ON l.stage_id = st.id
                WHERE (l.phone IN %(phones)s 
                   OR l.mobile IN %(phones)s 
                   OR l.partner_id IN (SELECT id FROM matched_partners))
                   AND (NOT %(has_major)s OR l.th_major_id IN %(major_ids)s)
                ORDER BY l.id DESC
                LIMIT 20
            )
            UNION ALL
            -- 3. Dữ liệu Khóa ngắn hạn APM
            (
                SELECT 
                    'apm'::text AS source_type,
                    'apm'::text AS module_type,
                    a.id AS record_id,
                    COALESCE(a.name_id_sequence, a.name, '')::text AS record_code,
                    COALESCE(p.name, '')::text AS partner_name,
                    a.th_partner_id AS partner_id,
                    ''::text AS partner_phone,
                    ''::text AS partner_email,
                    a.th_user_id AS consultant_id,
                    COALESCE(emp_u.work_phone, emp_u.mobile_phone, part_u.phone, part_u.mobile, '')::text AS consultant_phone,
                    u_mgr.id AS team_manager_id,
                    COALESCE(mgr.name, tm_p.name, '')::text AS manager_name,
                    COALESCE(mgr.work_phone, mgr.mobile_phone, tm_emp.work_phone, tm_emp.mobile_phone, tm_p.phone, tm_p.mobile, '')::text AS manager_phone,
                    COALESCE(t.name, '')::text AS team_or_class,
                    COALESCE(o.name, '')::text AS university_display,
                    NULL::integer AS major_id,
                    COALESCE((
                        SELECT array_agg(rel.product_product_id)
                        FROM product_product_th_apm_rel rel
                        WHERE rel.th_apm_id = a.id
                    ), ARRAY[]::integer[]) AS product_ids,
                    COALESCE((
                        SELECT string_agg(COALESCE(pt.name->>'vi_VN', pt.name->>'en_US', pt.name::text), ', ')
                        FROM product_product_th_apm_rel rel
                        JOIN product_product pp ON rel.product_product_id = pp.id
                        JOIN product_template pt ON pp.product_tmpl_id = pt.id
                        WHERE rel.th_apm_id = a.id
                    ), '')::text AS product_or_major,
                    CASE 
                        WHEN sd.name IS NOT NULL AND sd.name != '' AND lvl.name IS NOT NULL AND lvl.name != ''
                            THEN CONCAT(lvl.name, ' (', sd.name, ')')
                        ELSE COALESCE(lvl.name, sd.name, '')
                    END::text AS status_display
                FROM th_apm a
                LEFT JOIN res_partner p ON a.th_partner_id = p.id
                LEFT JOIN res_users u ON a.th_user_id = u.id
                LEFT JOIN res_partner part_u ON u.partner_id = part_u.id
                LEFT JOIN hr_employee emp_u ON emp_u.user_id = u.id AND emp_u.active = true
                LEFT JOIN hr_employee mgr ON emp_u.parent_id = mgr.id AND mgr.active = true
                LEFT JOIN res_users u_mgr ON mgr.user_id = u_mgr.id
                LEFT JOIN th_apm_team t ON a.th_apm_team_id = t.id
                LEFT JOIN res_users tm_u ON t.manager_id = tm_u.id
                LEFT JOIN res_partner tm_p ON tm_u.partner_id = tm_p.id
                LEFT JOIN hr_employee tm_emp ON tm_emp.user_id = tm_u.id AND tm_emp.active = true
                LEFT JOIN th_origin o ON a.th_origin_id = o.id
                LEFT JOIN th_apm_level lvl ON a.th_stage_id = lvl.id
                LEFT JOIN th_status_detail sd ON a.th_status_detail_id = sd.id
                WHERE (a.th_apm_phone IN %(phones)s 
                   OR a.th_partner_id IN (SELECT id FROM matched_partners))
                   AND (NOT %(has_major)s)
                ORDER BY a.id DESC
                LIMIT 20
            )
            UNION ALL
            -- 4. Dữ liệu Hồ sơ Sinh viên SRM (th.student)
            (
                SELECT 
                    'srm'::text AS source_type,
                    'srm'::text AS module_type,
                    s.id AS record_id,
                    COALESCE(s.th_student_code, s.name, '')::text AS record_code,
                    COALESCE(p.name, s.name, '')::text AS partner_name,
                    s.th_partner_id AS partner_id,
                    ''::text AS partner_phone,
                    ''::text AS partner_email,
                    s.th_user_id AS consultant_id,
                    COALESCE(emp_u.work_phone, emp_u.mobile_phone, part_u.phone, part_u.mobile, '')::text AS consultant_phone,
                    u_mgr.id AS team_manager_id,
                    COALESCE(mgr.name, tm_p.name, '')::text AS manager_name,
                    COALESCE(mgr.work_phone, mgr.mobile_phone, tm_emp.work_phone, tm_emp.mobile_phone, tm_p.phone, tm_p.mobile, '')::text AS manager_phone,
                    NULLIF(CONCAT_WS(' / ', s.th_class, s.th_specialization_class), '')::text AS team_or_class,
                    COALESCE(o.name, '')::text AS university_display,
                    s.th_major_id AS major_id,
                    ARRAY[]::integer[] AS product_ids,
                    COALESCE(m.name, '')::text AS product_or_major,
                    CONCAT_WS(' - ',
                        CASE 
                            WHEN s.th_fee_status = 'done' THEN 'Học phí: Hoàn thành'
                            WHEN s.th_fee_status = 'undone' THEN 'Học phí: Chưa hoàn thành'
                            ELSE NULL
                        END,
                        ls.name
                    )::text AS status_display
                FROM th_student s
                LEFT JOIN res_partner p ON s.th_partner_id = p.id
                LEFT JOIN res_users u ON s.th_user_id = u.id
                LEFT JOIN res_partner part_u ON u.partner_id = part_u.id
                LEFT JOIN hr_employee emp_u ON emp_u.user_id = u.id AND emp_u.active = true
                LEFT JOIN hr_employee mgr ON emp_u.parent_id = mgr.id AND mgr.active = true
                LEFT JOIN res_users u_mgr ON mgr.user_id = u_mgr.id
                LEFT JOIN res_partner tm_p ON u_mgr.partner_id = tm_p.id
                LEFT JOIN hr_employee tm_emp ON tm_emp.user_id = u_mgr.id AND tm_emp.active = true
                LEFT JOIN th_origin o ON s.th_origin_id = o.id
                LEFT JOIN th_major m ON s.th_major_id = m.id
                LEFT JOIN th_student_status ls ON s.th_learning_status_id = ls.id
                WHERE (s.th_partner_phone IN %(phones)s 
                   OR s.th_partner_phone2 IN %(phones)s 
                   OR s.th_partner_id IN (SELECT id FROM matched_partners))
                   AND (NOT %(has_major)s OR s.th_major_id IN %(major_ids)s)
                ORDER BY s.id DESC
                LIMIT 20
            );
        """
        self.env.cr.execute(single_query, {
            'phones': phones,
            'has_major': has_major,
            'major_ids': major_ids if major_ids else (0,),
        })
        all_rows = self.env.cr.dictfetchall()

        partner_row = next((r for r in all_rows if r['source_type'] == 'partner'), None)
        data_rows = [r for r in all_rows if r['source_type'] != 'partner']

        # Suy luận lại partner nếu ban đầu res_partner chưa tìm thấy
        inferred_partner_id = partner_row['partner_id'] if partner_row else next(
            (r['partner_id'] for r in data_rows if r.get('partner_id')), False
        )
        default_partner_name = partner_row['partner_name'] if partner_row else raw_phone

        def format_manager(name, phone):
            if name and phone:
                return f"{name} - {phone}"
            return name or ''

        # Tong hop du lieu vao cac danh sach rieng biet va tong hop
        crm_lines = []
        apm_lines = []
        srm_lines = []
        unified_lines = []

        for r in data_rows:
            p_ids = r.get('product_ids') or []
            if isinstance(p_ids, str):
                p_ids = [int(x) for x in p_ids.strip('{}').split(',') if x.isdigit()]

            mgr_name = format_manager(r['manager_name'], r['manager_phone'])
            cust_name = r['partner_name'] or default_partner_name
            consultant_user_id = r.get('consultant_id') or False
            team_mgr_user_id = r.get('team_manager_id') or False
            major_rec_id = r.get('major_id') or False

            # Dong tong hop (du phong tuong thich nguoc)
            unified_lines.append((0, 0, {
                'module_type': r['module_type'],
                'record_code': r['record_code'],
                'partner_name': cust_name,
                'consultant_id': consultant_user_id,
                'consultant_phone': r['consultant_phone'],
                'team_manager_id': team_mgr_user_id,
                'team_manager_name': mgr_name,
                'team_manager_phone': r['manager_phone'],
                'team_or_class': r['team_or_class'] or '',
                'university_display': r['university_display'] or '',
                'major_id': major_rec_id,
                'product_ids': [(6, 0, p_ids)],
                'product_or_major': r['product_or_major'] or '',
                'status_display': r['status_display'] or '',
            }))

            # Phan loai vao 3 bang rieng biet
            if r['module_type'] == 'crm':
                crm_lines.append((0, 0, {
                    'lead_id': r.get('record_id') or False,
                    'lead_code': r['record_code'],
                    'partner_name': cust_name,
                    'consultant_id': consultant_user_id,
                    'consultant_phone': r['consultant_phone'],
                    'team_manager_id': team_mgr_user_id,
                    'team_manager_name': mgr_name,
                    'team_manager_phone': r['manager_phone'],
                    'team_or_class': r['team_or_class'] or '',
                    'university_display': r['university_display'] or '',
                    'major_id': major_rec_id,
                    'status_display': r['status_display'] or '',
                }))
            elif r['module_type'] == 'apm':
                apm_lines.append((0, 0, {
                    'apm_id': r.get('record_id') or False,
                    'apm_code': r['record_code'],
                    'partner_name': cust_name,
                    'consultant_id': consultant_user_id,
                    'consultant_phone': r['consultant_phone'],
                    'team_manager_id': team_mgr_user_id,
                    'team_manager_name': mgr_name,
                    'team_manager_phone': r['manager_phone'],
                    'team_or_class': r['team_or_class'] or '',
                    'university_display': r['university_display'] or '',
                    'product_ids': [(6, 0, p_ids)],
                    'status_display': r['status_display'] or '',
                }))
            elif r['module_type'] == 'srm':
                srm_lines.append((0, 0, {
                    'student_id': r.get('record_id') or False,
                    'ticket_code': r['record_code'],
                    'partner_name': cust_name,
                    'consultant_id': consultant_user_id,
                    'consultant_phone': r['consultant_phone'],
                    'team_manager_id': team_mgr_user_id,
                    'team_manager_name': mgr_name,
                    'team_manager_phone': r['manager_phone'],
                    'team_or_class': r['team_or_class'] or '',
                    'university_display': r['university_display'] or '',
                    'major_id': major_rec_id,
                    'status_display': r['status_display'] or '',
                }))

        # Cap nhat du lieu vao ban ghi Wizard
        vals = {
            'partner_id': inferred_partner_id,
            'partner_name': partner_row['partner_name'] if partner_row else default_partner_name,
            'partner_phone': partner_row['partner_phone'] if partner_row and partner_row['partner_phone'] else raw_phone,
            'partner_email': partner_row['partner_email'] if partner_row else '',
            'crm_line_ids': [(5, 0, 0)] + crm_lines,
            'apm_line_ids': [(5, 0, 0)] + apm_lines,
            'srm_line_ids': [(5, 0, 0)] + srm_lines,
            'unified_line_ids': [(5, 0, 0)] + unified_lines,
        }

        self.write(vals)
        return self._reopen_wizard()


# =========================================================================
# CAC CLASS LINE DANG TRANSIENT MODEL PHUC VU HIEN THI DU LIEU TREN WIZARD
# =========================================================================

class CustomerLookupUnifiedLine(models.TransientModel):
    _name = 'th.customer.lookup.unified.line'
    _description = 'Bang Thong ke Tong hop Tra cuu Le tan'

    wizard_id = fields.Many2one('th.customer.lookup.wizard', string='Wizard', ondelete='cascade')
    module_type = fields.Selection([
        ('crm', 'Tuyển sinh'),
        ('apm', 'Ngắn hạn'),
        ('srm', 'Dài hạn')
    ], string='Phân hệ')
    record_code = fields.Char(string='Mã / Tên hồ sơ')
    partner_name = fields.Char(string='Tên KH / Sinh Viên')
    consultant_id = fields.Many2one('res.users', string='Người phụ trách')
    consultant_phone = fields.Char(string='SĐT Người phụ trách')
    team_manager_id = fields.Many2one('res.users', string='Quản lý nhóm')
    team_manager_name = fields.Char(string='Quản lý nhóm')
    team_manager_phone = fields.Char(string='SĐT Quản lý nhóm')
    team_or_class = fields.Char(string='Đội ngũ / Lớp')
    university_display = fields.Char(string='Trường / Dòng sản phẩm')
    major_id = fields.Many2one('th.major', string='Ngành học')
    product_ids = fields.Many2many('product.product', string='Sản phẩm')
    product_or_major = fields.Char(string='Ngành / Sản phẩm đăng ký')
    status_display = fields.Char(string='Trạng thái')


class CustomerLookupCrmLine(models.TransientModel):
    _name = 'th.customer.lookup.crm.line'
    _description = 'Ket qua Tra cuu CRM (Tu van tuyen sinh)'

    wizard_id = fields.Many2one('th.customer.lookup.wizard', string='Wizard', ondelete='cascade')
    lead_id = fields.Many2one('crm.lead', string='Cơ hội CRM')
    lead_code = fields.Char(string='Mã / Tên cơ hội')
    partner_name = fields.Char(string='Tên khách hàng')
    consultant_id = fields.Many2one('res.users', string='Người tư vấn (TVTS)')
    consultant_phone = fields.Char(string='SĐT Người tư vấn')
    team_manager_id = fields.Many2one('res.users', string='Quản lý nhóm')
    team_manager_name = fields.Char(string='Quản lý nhóm')
    team_manager_phone = fields.Char(string='SĐT Quản lý nhóm')
    team_or_class = fields.Char(string='Đội tư vấn')
    university_display = fields.Char(string='Trường đăng ký')
    major_id = fields.Many2one('th.major', string='Ngành học')
    status_display = fields.Char(string='Trạng thái')


class CustomerLookupApmLine(models.TransientModel):
    _name = 'th.customer.lookup.apm.line'
    _description = 'Ket qua Tra cuu APM (Dao tao ngan han)'

    wizard_id = fields.Many2one('th.customer.lookup.wizard', string='Wizard', ondelete='cascade')
    apm_id = fields.Many2one('th.apm', string='Hồ sơ APM')
    apm_code = fields.Char(string='Mã / Tên hồ sơ')
    partner_name = fields.Char(string='Tên khách hàng')
    consultant_id = fields.Many2one('res.users', string='Cán bộ APM phụ trách')
    consultant_phone = fields.Char(string='SĐT Cán bộ APM')
    team_manager_id = fields.Many2one('res.users', string='Quản lý nhóm')
    team_manager_name = fields.Char(string='Quản lý nhóm')
    team_manager_phone = fields.Char(string='SĐT Quản lý nhóm')
    team_or_class = fields.Char(string='Đội APM')
    university_display = fields.Char(string='Trường / Dòng sản phẩm')
    product_ids = fields.Many2many('product.product', string='Sản phẩm khóa học')
    status_display = fields.Char(string='Trạng thái')


class CustomerLookupSrmLine(models.TransientModel):
    _name = 'th.customer.lookup.srm.line'
    _description = 'Ket qua Tra cuu SRM (Cham soc sinh vien)'

    wizard_id = fields.Many2one('th.customer.lookup.wizard', string='Wizard', ondelete='cascade')
    student_id = fields.Many2one('th.student', string='Hồ sơ sinh viên')
    ticket_id = fields.Many2one('th.tuition.ticket', string='Phiếu thu học phí')
    ticket_code = fields.Char(string='Mã hồ sơ / MSV')
    partner_name = fields.Char(string='Tên sinh viên')
    consultant_id = fields.Many2one('res.users', string='Cán bộ chăm sóc')
    consultant_phone = fields.Char(string='SĐT Cán bộ')
    team_manager_id = fields.Many2one('res.users', string='Quản lý nhóm')
    team_manager_name = fields.Char(string='Quản lý nhóm')
    team_manager_phone = fields.Char(string='SĐT Quản lý nhóm')
    team_or_class = fields.Char(string='Lớp học')
    university_display = fields.Char(string='Trường học')
    major_id = fields.Many2one('th.major', string='Ngành học')
    status_display = fields.Char(string='Trạng thái')