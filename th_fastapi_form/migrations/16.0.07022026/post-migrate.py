# -*- coding: utf-8 -*-
import logging
from uuid import uuid4

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """
    Migration script để sinh UUID cho các bản ghi cũ
    trong bảng th.graduation.system và th.info.channel
    """
    _logger.info("Bắt đầu migration: Sinh UUID cho dữ liệu cũ")
    
    # Sinh UUID cho bảng th.graduation.system
    _logger.info("Đang xử lý UUID cho bảng th_graduation_system...")
    
    # Tìm các bản ghi không có UUID hoặc UUID rỗng
    cr.execute("""
        SELECT id 
        FROM th_graduation_system 
        WHERE uuid IS NULL OR uuid = ''
    """)
    graduation_records = cr.fetchall()
    
    if graduation_records:
        _logger.info(f"Tìm thấy {len(graduation_records)} bản ghi th_graduation_system không có UUID")
        for record in graduation_records:
            new_uuid = str(uuid4())
            cr.execute("""
                UPDATE th_graduation_system 
                SET uuid = %s 
                WHERE id = %s
            """, (new_uuid, record[0]))
        _logger.info(f"Đã sinh UUID cho {len(graduation_records)} bản ghi th_graduation_system")
    
    # Tìm và fix các UUID bị trùng lặp
    cr.execute("""
        SELECT uuid, array_agg(id ORDER BY id) as ids
        FROM th_graduation_system 
        WHERE uuid IS NOT NULL AND uuid != ''
        GROUP BY uuid 
        HAVING COUNT(*) > 1
    """)
    duplicate_graduation = cr.fetchall()
    
    if duplicate_graduation:
        _logger.warning(f"Tìm thấy {len(duplicate_graduation)} UUID bị trùng trong th_graduation_system")
        total_fixed = 0
        for uuid_val, ids in duplicate_graduation:
            # Giữ lại bản ghi đầu tiên, sinh UUID mới cho các bản ghi còn lại
            for record_id in ids[1:]:
                new_uuid = str(uuid4())
                cr.execute("""
                    UPDATE th_graduation_system 
                    SET uuid = %s 
                    WHERE id = %s
                """, (new_uuid, record_id))
                total_fixed += 1
        _logger.info(f"Đã fix {total_fixed} bản ghi UUID trùng lặp trong th_graduation_system")
    
    # Sinh UUID cho bảng th.info.channel
    _logger.info("Đang xử lý UUID cho bảng th_info_channel...")
    
    # Tìm các bản ghi không có UUID hoặc UUID rỗng
    cr.execute("""
        SELECT id 
        FROM th_info_channel 
        WHERE uuid IS NULL OR uuid = ''
    """)
    channel_records = cr.fetchall()
    
    if channel_records:
        _logger.info(f"Tìm thấy {len(channel_records)} bản ghi th_info_channel không có UUID")
        for record in channel_records:
            new_uuid = str(uuid4())
            cr.execute("""
                UPDATE th_info_channel 
                SET uuid = %s 
                WHERE id = %s
            """, (new_uuid, record[0]))
        _logger.info(f"Đã sinh UUID cho {len(channel_records)} bản ghi th_info_channel")
    
    # Tìm và fix các UUID bị trùng lặp
    cr.execute("""
        SELECT uuid, array_agg(id ORDER BY id) as ids
        FROM th_info_channel 
        WHERE uuid IS NOT NULL AND uuid != ''
        GROUP BY uuid 
        HAVING COUNT(*) > 1
    """)
    duplicate_channel = cr.fetchall()
    
    if duplicate_channel:
        _logger.warning(f"Tìm thấy {len(duplicate_channel)} UUID bị trùng trong th_info_channel")
        total_fixed = 0
        for uuid_val, ids in duplicate_channel:
            # Giữ lại bản ghi đầu tiên, sinh UUID mới cho các bản ghi còn lại
            for record_id in ids[1:]:
                new_uuid = str(uuid4())
                cr.execute("""
                    UPDATE th_info_channel 
                    SET uuid = %s 
                    WHERE id = %s
                """, (new_uuid, record_id))
                total_fixed += 1
        _logger.info(f"Đã fix {total_fixed} bản ghi UUID trùng lặp trong th_info_channel")
    
    _logger.info("Hoàn thành migration: Sinh UUID cho dữ liệu cũ")
