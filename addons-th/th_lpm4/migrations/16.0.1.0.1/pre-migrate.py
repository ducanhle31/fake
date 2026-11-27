# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Dọn dẹp liên kết khóa ngoại của 2 nhóm quyền cũ (group_lpm4_team_manager, group_lpm4_center_manager)
    và lưu tạm danh sách user để post-migrate chuyển sang nhóm quyền mới (group_lpm4_manager + group_lpm4_view_all).
    """
    _logger.info("th_lpm4 [pre-migrate]: Bắt đầu xử lý chuyển đổi nhóm quyền cũ sang cấu trúc 4 Role + 1 Checkbox...")

    cr.execute("""
        CREATE TEMP TABLE IF NOT EXISTS _tmp_lpm4_role_migration (
            old_xml_id VARCHAR,
            uid INTEGER
        );
    """)

    # 1. Lưu lại danh sách user đang thuộc group_lpm4_team_manager hoặc group_lpm4_center_manager
    cr.execute("""
        INSERT INTO _tmp_lpm4_role_migration (old_xml_id, uid)
        SELECT d.name, rel.uid
        FROM ir_model_data d
        JOIN res_groups_users_rel rel ON rel.gid = d.res_id
        WHERE d.module = 'th_lpm4'
          AND d.model = 'res.groups'
          AND d.name IN ('group_lpm4_team_manager', 'group_lpm4_center_manager');
    """)

    # 2. Đổi tên XML ID của group_lpm4_team_manager -> group_lpm4_manager (nếu group_lpm4_manager chưa tồn tại)
    cr.execute("""
        SELECT res_id FROM ir_model_data
        WHERE module = 'th_lpm4' AND model = 'res.groups' AND name = 'group_lpm4_manager'
    """)
    has_new_manager = cr.fetchone()

    if not has_new_manager:
        cr.execute("""
            UPDATE ir_model_data
            SET name = 'group_lpm4_manager'
            WHERE module = 'th_lpm4' AND model = 'res.groups' AND name = 'group_lpm4_team_manager'
        """)

    # 3. Gỡ liên kết trong rule_group_rel của các nhóm cũ sắp bị xóa để tránh lỗi ForeignKeyViolation (rule_group_rel_group_id_fkey)
    cr.execute("""
        DELETE FROM rule_group_rel
        WHERE group_id IN (
            SELECT res_id FROM ir_model_data
            WHERE module = 'th_lpm4'
              AND model = 'res.groups'
              AND name IN ('group_lpm4_team_manager', 'group_lpm4_center_manager')
        );
    """)
    _logger.info("th_lpm4 [pre-migrate]: Đã dọn sạch rule_group_rel cho các nhóm quyền cũ.")
