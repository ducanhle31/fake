# -*- coding: utf-8 -*-
import logging
from uuid import uuid4

_logger = logging.getLogger(__name__)


def migrate(cr, version):

    _logger.info("Bắt đầu migration: Sinh UUID cho dữ liệu cũ trong module th_setup_parameters")

    tables = [
        ('mail_message', 'mail.message'),
        ('th_origin', 'th.origin'),
        ('th_ownership_unit', 'th.ownership.unit'),
        ('res_partner', 'res.partner'),
        ('th_student_profile', 'th.student.profile'),
        ('th_major', 'th.major'),
        ('th_admission_station', 'th.admission.station'),
        ('th_admission_region', 'th.admission.region'),
        ('th_graduation_system', 'th.graduation.system'),
        ('product_category', 'product.category'),
        ('product_template', 'product.template'),
        ('th_status_category', 'th.status.category'),
        ('th_status_detail', 'th.status.detail'),
        ('th_info_channel', 'th.info.channel'),
        ('th_source_group', 'th.source.group'),
        ('sale_order', 'sale.order'),
        ('th_receipt_expenditure_book', 'th.receipt.expenditure.book'),
        ('res_users', 'res.users'),
    ]

    for table_name, model_name in tables:
        _generate_uuid_for_table(cr, table_name, model_name)

    _logger.info("Hoàn thành migration: Sinh UUID cho dữ liệu cũ trong module th_setup_parameters")


def _generate_uuid_for_table(cr, table_name, model_name):

    _logger.info("Đang xử lý UUID cho bảng %s (%s)...", table_name, model_name)

    cr.execute("""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.tables
            WHERE table_name = %s
        )
    """, (table_name,))
    if not cr.fetchone()[0]:
        _logger.warning("Bảng %s không tồn tại, bỏ qua.", table_name)
        return

    cr.execute("""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_name = %s AND column_name = 'th_uuid'
        )
    """, (table_name,))
    if not cr.fetchone()[0]:
        _logger.warning("Cột th_uuid không tồn tại trong bảng %s, bỏ qua.", table_name)
        return

    cr.execute("""
        SELECT id
        FROM {table}
        WHERE th_uuid IS NULL OR th_uuid = ''
    """.format(table=table_name))
    missing_records = cr.fetchall()

    if missing_records:
        _logger.info(
            "Tìm thấy %d bản ghi %s không có UUID",
            len(missing_records), model_name
        )
        for record in missing_records:
            new_uuid = str(uuid4())
            cr.execute("""
                UPDATE {table}
                SET th_uuid = %s
                WHERE id = %s
            """.format(table=table_name), (new_uuid, record[0]))
        _logger.info(
            "Đã sinh UUID cho %d bản ghi %s",
            len(missing_records), model_name
        )

    cr.execute("""
        SELECT th_uuid, array_agg(id ORDER BY id) AS ids
        FROM {table}
        WHERE th_uuid IS NOT NULL AND th_uuid != ''
        GROUP BY th_uuid
        HAVING COUNT(*) > 1
    """.format(table=table_name))
    duplicate_records = cr.fetchall()

    if duplicate_records:
        _logger.warning(
            "Tìm thấy %d UUID bị trùng trong bảng %s",
            len(duplicate_records), table_name
        )
        total_fixed = 0
        for uuid_val, ids in duplicate_records:
            for record_id in ids[1:]:
                new_uuid = str(uuid4())
                cr.execute("""
                    UPDATE {table}
                    SET th_uuid = %s
                    WHERE id = %s
                """.format(table=table_name), (new_uuid, record_id))
                total_fixed += 1
        _logger.info(
            "Đã sửa %d bản ghi UUID trùng lặp trong bảng %s",
            total_fixed, table_name
        )
    else:
        _logger.info("Không có UUID trùng lặp trong bảng %s.", table_name)
