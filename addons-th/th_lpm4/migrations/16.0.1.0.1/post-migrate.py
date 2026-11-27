# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Khôi phục quyền cho các tài khoản Quản lý nhóm / Quản lý trung tâm cũ sau khi nạp xong th_security.xml mới."""
    cr.execute("""
        SELECT EXISTS (
            SELECT FROM information_schema.tables
            WHERE table_name = '_tmp_lpm4_role_migration'
        );
    """)
    if not cr.fetchone()[0]:
        return

    cr.execute("""
        SELECT name, res_id FROM ir_model_data
        WHERE module = 'th_lpm4'
          AND model = 'res.groups'
          AND name IN ('group_lpm4_employee_02', 'group_lpm4_employee_01', 'group_lpm4_manager', 'group_lpm4_view_all');
    """)
    group_map = dict(cr.fetchall())
    mgr_gid = group_map.get('group_lpm4_manager')
    emp01_gid = group_map.get('group_lpm4_employee_01')
    emp02_gid = group_map.get('group_lpm4_employee_02')
    view_all_gid = group_map.get('group_lpm4_view_all')

    if not mgr_gid:
        return

    cr.execute("SELECT old_xml_id, uid FROM _tmp_lpm4_role_migration;")
    rows = cr.fetchall()

    for old_xml_id, uid in rows:
        # Gán group_lpm4_manager cùng các implied groups (employee_01, employee_02)
        for gid in filter(None, [mgr_gid, emp01_gid, emp02_gid]):
            cr.execute("""
                INSERT INTO res_groups_users_rel (gid, uid)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING;
            """, (gid, uid))

        # Nếu trước đây là Quản lý trung tâm -> tích thêm quyền LPM4 - Xem tất cả
        if old_xml_id == 'group_lpm4_center_manager' and view_all_gid:
            cr.execute("""
                INSERT INTO res_groups_users_rel (gid, uid)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING;
            """, (view_all_gid, uid))

    _logger.info("th_lpm4 [post-migrate]: Đã chuyển đổi thành công %s bản ghi phân quyền người dùng sang cấu trúc mới.", len(rows))
