# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    _migrate_rename_score_columns(cr)


def _migrate_rename_score_columns(cr):
    """
    Copy dữ liệu từ cột cũ (th_subject_score_1/2/3) sang cột mới (th_subject_score_1/2/3)
    trước khi Odoo upgrade tạo cột mới. Pre-migrate chạy TRƯỚC khi ALTER TABLE của Odoo.
    """
    _logger.info("Bắt đầu migration: Đổi tên cột điểm lớp 12 trong th_student_profile")

    cr.execute("""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.tables WHERE table_name = 'th_student_profile'
        )
    """)
    if not cr.fetchone()[0]:
        _logger.warning("Bảng th_student_profile không tồn tại, bỏ qua migration đổi tên cột điểm.")
        return

    column_renames = [
        ('th_subject_score_1', 'th_subject_score_1'),
        ('th_subject_score_2', 'th_subject_score_2'),
        ('th_subject_score_3', 'th_subject_score_3'),
    ]

    for old_col, new_col in column_renames:
        cr.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'th_student_profile' AND column_name = %s
            )
        """, (old_col,))
        old_exists = cr.fetchone()[0]

        cr.execute("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'th_student_profile' AND column_name = %s
            )
        """, (new_col,))
        new_exists = cr.fetchone()[0]

        if not old_exists:
            _logger.info("Cột cũ %s không tồn tại, bỏ qua.", old_col)
            continue

        if not new_exists:
            cr.execute("""
                ALTER TABLE th_student_profile
                ADD COLUMN {new_col} double precision
            """.format(new_col=new_col))
            _logger.info("Đã tạo cột mới %s.", new_col)

        cr.execute("""
            UPDATE th_student_profile
            SET {new_col} = {old_col}
            WHERE {old_col} IS NOT NULL AND {old_col} != 0
        """.format(new_col=new_col, old_col=old_col))

        _logger.info("Đã copy dữ liệu từ %s sang %s trong th_student_profile (%d bản ghi).",
                     old_col, new_col, cr.rowcount)

    _logger.info("Hoàn thành migration: Đổi tên cột điểm lớp 12")
