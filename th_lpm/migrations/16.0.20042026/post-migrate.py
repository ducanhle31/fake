# -*- coding: utf-8 -*-
import logging

_logger = logging.getLogger(__name__)

def migrate(cr, version):
    _logger.info(
        "Bắt đầu migration: Chuyển 'Phân loại môn' từ Many2one/Selection sang Char trong module th_lpm"
    )

    try:
        # Tổng số record trước migrate
        cr.execute("""
            SELECT COUNT(*)
            FROM th_product_manufacturing
        """)
        total_records = cr.fetchone()[0]
        _logger.info("Tổng số bản ghi th_product_manufacturing: %s", total_records)

        # Số record đang trống field mới trước migrate
        cr.execute("""
            SELECT COUNT(*)
            FROM th_product_manufacturing
            WHERE COALESCE(th_object_type_name, '') = ''
        """)
        empty_before = cr.fetchone()[0]
        _logger.info("Số bản ghi chưa có 'th_object_type_name' trước migrate: %s", empty_before)

        # Ưu tiên lấy từ many2one cấu hình
        cr.execute("""
            UPDATE th_product_manufacturing pm
            SET th_object_type_name = ot.name
            FROM th_object_type ot
            WHERE pm.th_object_type_id = ot.id
              AND COALESCE(pm.th_object_type_name, '') = ''
        """)
        updated_from_many2one = cr.rowcount
        _logger.info("Đã cập nhật %s bản ghi từ field Many2one 'th_object_type_id'", updated_from_many2one)

        # Nếu chưa có thì map từ selection cũ
        cr.execute("""
            UPDATE th_product_manufacturing
            SET th_object_type_name = CASE th_object_type
                WHEN 'base' THEN 'Cơ sở'
                WHEN 'specialized' THEN 'Chuyên ngành'
                WHEN 'outline' THEN 'Đại cương'
                WHEN 'internship' THEN 'Thực tập'
                WHEN 'project' THEN 'Đề án, đồ án'
                WHEN 'practice' THEN 'Thực tập - rèn luyện'
                ELSE th_object_type_name
            END
            WHERE COALESCE(th_object_type_name, '') = ''
              AND th_object_type IS NOT NULL
        """)
        updated_from_selection = cr.rowcount
        _logger.info("Đã cập nhật %s bản ghi từ field Selection 'th_object_type'", updated_from_selection)

        # Kiểm tra lại sau migrate
        cr.execute("""
            SELECT COUNT(*)
            FROM th_product_manufacturing
            WHERE COALESCE(th_object_type_name, '') = ''
        """)
        empty_after = cr.fetchone()[0]
        _logger.info("Số bản ghi còn trống 'th_object_type_name' sau migrate: %s", empty_after)

        _logger.info(
            "Hoàn tất migration 'Phân loại môn'. "
            "Tổng: %s | Từ Many2one: %s | Từ Selection: %s | Còn trống: %s",
            total_records,
            updated_from_many2one,
            updated_from_selection,
            empty_after
        )

    except Exception as e:
        _logger.exception(
            "Lỗi migration 'Phân loại môn' trong module th_lpm: %s",
            e
        )
        raise
