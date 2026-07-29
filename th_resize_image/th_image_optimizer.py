#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# TH Image Optimizer - Chuyển ảnh PNG/JPEG sang WebP lossy cho Odoo filestore

import os
import sys
import csv
import shutil
import hashlib
import subprocess
import tempfile
import argparse
import logging
import json
from datetime import datetime
from pathlib import Path
from collections import defaultdict

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False


# Cấu hình mặc định
TH_DEFAULT_CONFIG = {
    'webp_quality': 82,
    'webp_method': 4,
    'min_file_size': 1024,
    'backup_suffix': '.th_backup',
}

# Chỉ hỗ trợ PNG và JPEG để chuyển sang WebP
TH_SUPPORTED_MIME_TYPES = {'image/png', 'image/jpeg', 'image/jpg'}


# LOGGING
def th_setup_logging(log_file=None, verbose=False):
    """Cấu hình logging cho tool."""
    log_level = logging.DEBUG if verbose else logging.INFO
    log_format = '%(asctime)s [%(levelname)s] %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'

    import io
    utf8_stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

    handlers = [logging.StreamHandler(utf8_stdout)]
    if log_file:
        # Tạo file log riêng cho mỗi lần chạy (bao gồm dd_hh_mm_ss)
        time_str = datetime.now().strftime('%Y%m%d_%H%M%S')
        if os.path.isdir(log_file) or not os.path.splitext(log_file)[1]:
            os.makedirs(log_file, exist_ok=True)
            actual_log_path = os.path.join(log_file, f"optimizer_{time_str}.log")
        else:
            log_dir = os.path.dirname(log_file)
            if log_dir:
                os.makedirs(log_dir, exist_ok=True)
            base, ext = os.path.splitext(os.path.basename(log_file))
            actual_log_path = os.path.join(log_dir, f"{base}_{time_str}{ext}")

        handlers.append(logging.FileHandler(actual_log_path, encoding='utf-8'))

    logging.basicConfig(
        level=log_level,
        format=log_format,
        datefmt=date_format,
        handlers=handlers,
    )
    return logging.getLogger('th_image_optimizer')


# PHÁT HIỆN CÔNG CỤ
def th_detect_tools(logger):
    """Kiểm tra Pillow có hỗ trợ WebP không - bắt buộc phải có."""
    try:
        from PIL import features
        has_webp = features.check('webp')
    except ImportError:
        has_webp = False

    if has_webp:
        logger.info("Pillow WebP: Có sẵn")
    else:
        logger.error("Pillow WebP không khả dụng. Cài: pip install Pillow")
        sys.exit(1)

    return {'pillow_webp': True}


# NHẬN DIỆN LOẠI FILE
def th_detect_image_type(file_path):
    """Nhận diện loại ảnh từ magic bytes (header)."""
    try:
        with open(file_path, 'rb') as f:
            header = f.read(16)

        # PNG: 89 50 4E 47
        if header[:4] == b'\x89PNG':
            return 'image/png'
        # JPEG: FF D8 FF
        if header[:3] == b'\xff\xd8\xff':
            return 'image/jpeg'
        # WebP: RIFF....WEBP (bỏ qua, đã là WebP rồi)
        if header[:4] == b'RIFF' and header[8:12] == b'WEBP':
            return 'image/webp'

        return None
    except Exception:
        return None


# ĐỌC DANH SÁCH FILE
def th_read_csv_file_list(csv_path, logger):
    """
    Đọc file CSV chứa danh sách store_fname và mimetype.
    Trả về danh sách unique dict: {'store_fname': ..., 'mimetype': ...}
    """
    file_list = []
    seen = set()

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                store_fname = row.get('store_fname', '').strip().strip('"')
                mimetype = row.get('mimetype', '').strip().strip('"')

                if not store_fname or not mimetype:
                    continue

                # Bỏ qua trùng lặp
                if store_fname in seen:
                    continue
                seen.add(store_fname)

                file_list.append({
                    'store_fname': store_fname,
                    'mimetype': mimetype,
                })
    except Exception as e:
        logger.error(f"Lỗi đọc CSV: {e}")
        sys.exit(1)

    logger.info(f"Đọc CSV: {len(file_list)} file unique (từ {csv_path})")
    return file_list


def th_scan_filestore_directory(filestore_path, logger):
    """
    Quét trực tiếp thư mục filestore, tự nhận diện loại file.
    Sử dụng khi không có CSV và không có kết nối DB.
    """
    file_list = []
    filestore = Path(filestore_path)

    if not filestore.exists():
        logger.error(f"Thư mục filestore không tồn tại: {filestore_path}")
        sys.exit(1)

    for subdir in sorted(filestore.iterdir()):
        if not subdir.is_dir():
            continue
        for fpath in subdir.iterdir():
            if not fpath.is_file():
                continue

            # Nhận diện loại ảnh từ header bytes
            mimetype = th_detect_image_type(fpath)
            if mimetype and mimetype in TH_SUPPORTED_MIME_TYPES:
                rel_path = f"{subdir.name}/{fpath.name}"
                file_list.append({
                    'store_fname': rel_path,
                    'mimetype': mimetype,
                })

    logger.info(f"Quét filestore: {len(file_list)} file ảnh PNG/JPEG tìm thấy")
    return file_list


# ENGINE CHUYỂN WEBP LOSSY
def th_convert_to_webp(input_path, output_path, quality=82, method=4, logger=None):
    """
    Convert ảnh PNG/JPEG sang WebP lossy bằng Pillow.
    Giữ nguyên alpha channel nếu ảnh có transparency.
    """
    try:
        from PIL import Image, ImageFile

        # Cho phép đọc file ảnh bị cắt ngắn
        ImageFile.LOAD_TRUNCATED_IMAGES = True

        with Image.open(input_path) as img:
            img.load()

            # Giữ alpha nếu ảnh có transparency, ngược lại dùng RGB
            if img.mode in ('RGBA', 'LA') or ('transparency' in img.info):
                th_converted = img.convert('RGBA')
            else:
                th_converted = img.convert('RGB') if img.mode != 'RGB' else img

            th_converted.save(
                str(output_path),
                format='WEBP',
                quality=quality,
                method=method,
                optimize=True,
            )

        return True
    except Exception as e:
        if logger:
            logger.debug(f"  WebP convert error: {e}")
        return False


def th_compress_file(file_path, mimetype, config, logger):
    """
    Chuyển một file ảnh sang WebP lossy.
    Trả về (success, output_path, original_size, new_size).
    File WebP được lưu tạm, gọi hàm khác để thay thế vào vị trí đích.
    """
    original_size = os.path.getsize(file_path)

    # Bỏ qua file quá nhỏ
    if original_size < config['min_file_size']:
        logger.debug(f"  Bỏ qua (< {config['min_file_size']} bytes)")
        return False, None, original_size, original_size

    # Tạo file tạm để lưu output WebP
    fd, tmp_output = tempfile.mkstemp(suffix='.webp')
    os.close(fd)

    try:
        if mimetype not in TH_SUPPORTED_MIME_TYPES:
            logger.debug(f"  Bỏ qua mimetype không hỗ trợ: {mimetype}")
            os.remove(tmp_output)
            return False, None, original_size, original_size

        success = th_convert_to_webp(
            file_path,
            tmp_output,
            quality=config['webp_quality'],
            method=config['webp_method'],
            logger=logger,
        )

        if success and os.path.exists(tmp_output):
            new_size = os.path.getsize(tmp_output)

            if config.get('force_webp', False) or new_size < original_size:
                return True, tmp_output, original_size, new_size
            else:
                logger.debug(f"  File WebP không nhỏ hơn gốc, bỏ qua")

        # Dọn dẹp nếu không thành công
        if os.path.exists(tmp_output):
            os.remove(tmp_output)
        return False, None, original_size, original_size

    except Exception as e:
        if os.path.exists(tmp_output):
            os.remove(tmp_output)
        logger.error(f"  Lỗi nén: {e}")
        return False, None, original_size, original_size


# BACKUP VÀ THAY THẾ FILE
def th_backup_source_file(source_path, backup_dir, logger=None):
    """Tạo backup cho file gốc trước khi thay thế."""
    try:
        if not backup_dir or not os.path.exists(source_path):
            return None, None

        # Giữ nguyên cấu trúc thư mục trong backup
        rel = os.path.relpath(source_path, start=os.path.dirname(os.path.dirname(source_path)))
        backup_path = os.path.join(backup_dir, rel)
        os.makedirs(os.path.dirname(backup_path), exist_ok=True)

        shutil.copy2(str(source_path), str(backup_path))
        if logger:
            logger.debug(f"  Backup file gốc: {backup_path}")

        # Đường dẫn tương đối lưu vào file CSV báo cáo: _th_backup_YYYYMMDD_HHMMSS/subfolder/file
        folder_name = os.path.basename(backup_dir)
        rel_backup_path = os.path.join(folder_name, rel).replace('\\', '/')

        return backup_path, rel_backup_path
    except Exception as e:
        if logger:
            logger.warning(f"  Lỗi tạo backup file gốc: {e}")
        return None, None


def th_replace_file_inplace(target_path, compressed_path, backup_dir=None, logger=None):
    """
    Di chuyển file nén tạm vào vị trí đích.
    target_path là đường dẫn file WebP mới (có thể khác file gốc).
    """
    try:
        os.makedirs(os.path.dirname(str(target_path)), exist_ok=True)
        shutil.move(str(compressed_path), str(target_path))
        os.chmod(str(target_path), 0o644)
        return True
    except Exception as e:
        if logger:
            logger.error(f"  Lỗi thay thế file: {e}")
        # Dọn dẹp file tạm nếu lỗi
        if os.path.exists(compressed_path):
            os.remove(compressed_path)
        return False


# DATABASE
def th_get_db_connection(args, logger):
    """Kết nối cơ sở dữ liệu PostgreSQL."""
    if not HAS_PSYCOPG2:
        logger.error("Thư viện psycopg2 chưa được cài đặt. Không thể kết nối database.")
        sys.exit(1)

    db_name = getattr(args, 'db_name', None)
    if not db_name:
        logger.error("Chưa chỉ định tên database (--db-name hoặc trong file config).")
        sys.exit(1)

    db_host = getattr(args, 'db_host', 'localhost')
    db_port = getattr(args, 'db_port', 5432)
    db_user = getattr(args, 'db_user', 'odoo')
    db_password = getattr(args, 'db_password', '')

    logger.info(f"Kết nối database PostgreSQL: {db_user}@{db_host}:{db_port}/{db_name}")
    try:
        conn = psycopg2.connect(
            host=db_host,
            port=db_port,
            database=db_name,
            user=db_user,
            password=db_password
        )
        return conn
    except Exception as e:
        logger.error(f"Kết nối database thất bại: {e}")
        sys.exit(1)


def th_get_files_from_db(conn, days_back, logger, limit=None):
    """Lấy danh sách các file PNG/JPEG cần chuyển WebP từ database."""
    files = []
    # Loại trừ các model chứa ảnh icon/UI hệ thống để tránh lỗi xung đột tệp đính kèm khi cập nhật/nâng cấp module
    query = """
        SELECT id, store_fname, mimetype, checksum, file_size
        FROM ir_attachment
        WHERE store_fname IS NOT NULL
          AND mimetype IN ('image/png', 'image/jpeg', 'image/jpg')
          AND (res_model IS NULL OR res_model NOT IN ('ir.ui.menu', 'ir.module.module', 'payment.icon', 'ir.ui.view', 'payment.provider', 'approval.category', 'gamification.karma.rank', 'gamification.badge', 'lunch.product.category', 'res.lang', 'chatbot.script', 'res.company', 'theme.ir.attachment', 'spreadsheet.template', 'product.product', 'product.template'))
          AND write_date >= NOW() - INTERVAL %s
        ORDER BY id ASC
    """
    params = [f"{days_back} days"]
    if limit and limit > 0:
        query += " LIMIT %s"
        params.append(limit)
    query += ";"

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:

            cur.execute(query, tuple(params))
            rows = cur.fetchall()
            for row in rows:
                files.append({
                    'id': row['id'],
                    'store_fname': row['store_fname'],
                    'mimetype': row['mimetype'],
                    'original_checksum': row['checksum'],
                    'original_size': row['file_size']
                })
        logger.info(f"Lấy thành công {len(files)} file từ database trong vòng {days_back} ngày gần nhất.")
    except Exception as e:
        logger.error(f"Truy vấn danh sách attachment từ DB thất bại: {e}")
        sys.exit(1)
    return files


def th_update_db_attachment(conn, old_store_fname, new_store_fname, new_checksum, new_size, logger):
    """Cập nhật thông tin attachment trong database sau khi chuyển sang WebP."""
    query = """
        UPDATE ir_attachment
        SET store_fname = %s,
            mimetype = %s,
            checksum = %s,
            file_size = %s
        WHERE store_fname = %s;
    """
    try:
        with conn.cursor() as cur:
            cur.execute(query, (
                new_store_fname,
                'image/webp',
                new_checksum,
                new_size,
                old_store_fname
            ))
            conn.commit()
            return True
    except Exception as e:
        conn.rollback()
        logger.error(f"Cập nhật database thất bại cho store_fname {old_store_fname}: {e}")
        return False


# SQL SCRIPT (dự phòng khi không kết nối DB trực tiếp)
def th_generate_sql_update(old_store_fname, new_store_fname, file_path, logger=None):
    """Tạo câu SQL UPDATE cho ir_attachment sau khi convert sang WebP."""
    try:
        new_size = os.path.getsize(file_path)
        with open(file_path, 'rb') as f:
            new_checksum = hashlib.sha1(f.read()).hexdigest()

        sql = (
            f"UPDATE ir_attachment SET "
            f"store_fname = '{new_store_fname}', "
            f"mimetype = 'image/webp', "
            f"checksum = '{new_checksum}', "
            f"file_size = {new_size} "
            f"WHERE store_fname = '{old_store_fname}';"
        )
        return sql, new_checksum
    except Exception as e:
        if logger:
            logger.error(f"  Lỗi tạo SQL: {e}")
        return None, None


# ROLLBACK
def th_rollback_from_csv(csv_path, filestore_path, conn, logger, backup_dir=None):
    """Khôi phục trạng thái ban đầu của file vật lý và DB dựa trên file CSV báo cáo."""
    if not os.path.exists(csv_path):
        logger.error(f"File CSV báo cáo không tồn tại: {csv_path}")
        sys.exit(1)

    logger.info(f"Bắt đầu quy trình rollback từ file báo cáo: {csv_path}")

    rollback_count = 0
    error_count = 0

    try:
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
    except Exception as e:
        logger.error(f"Không thể đọc file CSV báo cáo: {e}")
        sys.exit(1)

    for idx, row in enumerate(rows, 1):
        status = row.get('status', '').strip()
        # Chỉ rollback các file đã convert thành công
        if status != 'CONVERTED_WEBP':
            continue

        attachment_id = row.get('attachment_id')
        store_fname = row.get('store_fname')
        new_store_fname = row.get('new_store_fname')
        mimetype = row.get('mimetype')
        original_size = row.get('original_size')
        original_checksum = row.get('original_checksum')
        backup_path = row.get('backup_path')

        if not store_fname or not backup_path:
            logger.warning(f"Bỏ qua dòng {idx}: Thiếu store_fname hoặc backup_path")
            continue

        logger.debug(f"Rollback file: {store_fname} (ID {attachment_id})")

        original_dest = Path(filestore_path) / store_fname
        new_dest = Path(filestore_path) / new_store_fname if new_store_fname else original_dest

        # Tìm file backup
        actual_backup_path = None
        candidates = []

        # 1. Ưu tiên ghép backup_dir (truyền vào từ CLI param hoặc file config JSON) với backup_path tương đối từ CSV
        if backup_dir and backup_path:
            candidates.append(Path(backup_dir) / backup_path)
            if '_th_backup_' in backup_path:
                parts = backup_path.split('_th_backup_')
                relative_backup = '_th_backup_' + parts[1]
                candidates.append(Path(backup_dir) / relative_backup)

        # 2. Nếu backup_path trong CSV là đường dẫn tuyệt đối (bản ghi cũ)
        if backup_path and os.path.isabs(backup_path):
            candidates.append(Path(backup_path))

        # 3. Tìm tương đối với filestore hoặc thư mục cha của filestore
        if backup_path:
            candidates.append(Path(filestore_path) / backup_path)
            candidates.append(Path(filestore_path).parent / backup_path)
            if '_th_backup_' in backup_path:
                parts = backup_path.split('_th_backup_')
                relative_backup = '_th_backup_' + parts[1]
                candidates.append(Path(filestore_path) / relative_backup)
                candidates.append(Path(filestore_path).parent / relative_backup)

        for candidate in candidates:
            if candidate and candidate.exists():
                actual_backup_path = str(candidate)
                break

        if not actual_backup_path or not os.path.exists(actual_backup_path):
            logger.error(f"  Không tìm thấy file backup tại: {backup_path}")
            error_count += 1
            continue

        try:
            # Khôi phục file gốc từ backup
            os.makedirs(original_dest.parent, exist_ok=True)
            shutil.copy2(actual_backup_path, original_dest)
            os.chmod(original_dest, 0o644)

            # Xóa file WebP đã tạo nếu khác với file gốc
            if original_dest != new_dest and os.path.exists(new_dest):
                os.remove(new_dest)

            logger.debug(f"Khôi phục file vật lý thành công: {store_fname}")
        except Exception as e:
            logger.error(f"Khôi phục file vật lý thất bại cho {store_fname}: {e}")
            error_count += 1
            continue

        # Cập nhật lại database nếu có kết nối
        if conn:
            try:
                if not original_checksum and os.path.exists(original_dest):
                    with open(original_dest, 'rb') as f_orig:
                        original_checksum = hashlib.sha1(f_orig.read()).hexdigest()

                query = """
                    UPDATE ir_attachment
                    SET store_fname = %s,
                        mimetype = %s,
                        checksum = %s,
                        file_size = %s
                    WHERE store_fname = %s;
                """
                with conn.cursor() as cur:
                    cur.execute(query, (
                        store_fname,
                        mimetype,
                        original_checksum,
                        original_size,
                        new_store_fname if new_store_fname else store_fname
                    ))
                    conn.commit()
                logger.debug(f"Khôi phục thông tin DB thành công cho {store_fname}")
            except Exception as e:
                if conn:
                    conn.rollback()
                logger.error(f"Khôi phục DB thất bại cho store_fname {store_fname}: {e}")
                error_count += 1
                continue
        else:
            logger.warning(f"Bỏ qua rollback DB cho {store_fname} vì không có kết nối DB")

        rollback_count += 1

    logger.info("=" * 60)
    logger.info("KẾT QUẢ ROLLBACK")
    logger.info("=" * 60)
    logger.info(f"  Thành công : {rollback_count} file")
    logger.info(f"  Thất bại   : {error_count} file")
    logger.info("=" * 60)


# BÁO CÁO
def th_format_size(size_bytes):
    """Chuyển đổi bytes sang đơn vị đọc được."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def th_print_report(results, logger):
    """In báo cáo tổng kết sau khi chạy."""
    total_files = results['total_files']
    compressed = results['compressed']
    skipped = results['skipped']
    errors = results['errors']
    total_original = results['total_original_size']
    total_new = results['total_new_size']
    saved = total_original - total_new

    logger.info("")
    logger.info("=" * 60)
    logger.info("  BÁO CÁO CHUYỂN ĐỔI WEBP")
    logger.info("=" * 60)
    logger.info(f"  Tổng file quét        : {total_files}")
    logger.info(f"  File đã convert WebP  : {compressed}")
    logger.info(f"  File bỏ qua           : {skipped}")
    logger.info(f"  File lỗi              : {errors}")
    logger.info("-" * 60)
    logger.info(f"  Dung lượng gốc        : {th_format_size(total_original)}")
    logger.info(f"  Dung lượng sau convert: {th_format_size(total_new)}")
    logger.info(f"  Tiết kiệm             : {th_format_size(saved)}")
    if total_original > 0:
        pct = (saved / total_original) * 100
        logger.info(f"  Tỷ lệ giảm            : {pct:.1f}%")
    logger.info("=" * 60)

    # Thống kê chi tiết theo nguồn gốc (PNG vs JPEG)
    if results.get('by_source'):
        logger.info("")
        logger.info("  THỐNG KÊ THEO NGUỒN GỐC:")
        logger.info("-" * 60)
        for source_mime, stats in results['by_source'].items():
            if stats['count'] > 0:
                reduction = 0
                if stats['original'] > 0:
                    reduction = ((stats['original'] - stats['compressed']) / stats['original']) * 100
                logger.info(f"  {source_mime.upper()}:")
                logger.info(f"    Số file : {stats['count']} | Gốc: {th_format_size(stats['original'])} | WebP: {th_format_size(stats['compressed'])} | Giảm: {reduction:.1f}%")
        logger.info("=" * 60)


def th_write_csv_report(detail_rows, target_dir, logger):
    """Xuất báo cáo chi tiết ra file CSV."""
    if not detail_rows:
        return None
    report_name = f'th_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'

    # Xác định thư mục lưu báo cáo
    if target_dir:
        if os.path.exists(target_dir) and not os.path.isdir(target_dir):
            output_dir = os.path.dirname(target_dir)
        else:
            output_dir = target_dir
            try:
                os.makedirs(output_dir, exist_ok=True)
            except Exception:
                pass
    else:
        output_dir = '.'

    fieldnames = [
        'attachment_id', 'store_fname', 'new_store_fname',
        'mimetype', 'original_size', 'new_size',
        'original_checksum', 'backup_path',
        'saved', 'saved_pct', 'status',
    ]

    try:
        report_path = os.path.join(output_dir, report_name)
        with open(report_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(detail_rows)
        logger.info(f"Báo cáo chi tiết đã lưu tại: {report_path}")
        return report_path
    except Exception as e:
        # Fallback: lưu cùng thư mục script
        report_path = os.path.join(os.path.dirname(__file__), report_name)
        try:
            with open(report_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(detail_rows)
            logger.info(f"Báo cáo chi tiết đã lưu tại: {report_path}")
            return report_path
        except Exception as ex:
            logger.error(f"Không thể xuất file báo cáo CSV: {ex}")
            return None


# CẤU HÌNH
def th_load_config(config_path, args, logger):
    """Đọc cấu hình từ file JSON và cập nhật vào args."""
    if not config_path:
        return args
    try:
        if not os.path.exists(config_path):
            logger.error(f"File cấu hình không tồn tại: {config_path}")
            sys.exit(1)

        with open(config_path, 'r', encoding='utf-8') as f:
            config_data = json.load(f)

        # Override cấu hình database
        db_conf = config_data.get('database', {})
        if 'host' in db_conf:
            args.db_host = db_conf['host']
        if 'port' in db_conf:
            args.db_port = db_conf['port']
        if 'name' in db_conf:
            args.db_name = db_conf['name']
        if 'user' in db_conf:
            args.db_user = db_conf['user']
        if 'password' in db_conf:
            args.db_password = db_conf['password']

        # Override cấu hình optimizer (chỉ các key WebP)
        opt_conf = config_data.get('optimizer', {})
        key_map = {
            'webp_quality': 'webp_quality',
            'webp_method': 'webp_method',
            'min_size': 'min_size',
            'days_back': 'days_back',
            'backup': 'backup',
            'max_error_rate': 'max_error_rate',
            'log_file': 'log_file',
            'number_file': 'number_file',
            'backup_dir': 'backup_dir',
            'force_webp': 'force_webp',
        }
        for key, attr in key_map.items():
            if key in opt_conf:
                val = opt_conf[key]
                if key == 'backup':
                    args.backup = val
                    args.no_backup = not val
                else:
                    setattr(args, attr, val)

        logger.info(f"Tải cấu hình thành công từ file JSON: {config_path}")
    except Exception as e:
        logger.error(f"Lỗi đọc file cấu hình JSON: {e}")
        sys.exit(1)
    return args


# HÀM CHÍNH
def th_run_optimizer(args):
    """Hàm chính chạy toàn bộ quy trình chuyển đổi WebP lossy."""

    # Khởi tạo logging
    log_file = getattr(args, 'log_file', None) or 'optimizer.log'
    logger = th_setup_logging(log_file=log_file, verbose=args.verbose)

    # Khởi tạo kết nối DB nếu có cấu hình
    conn = None
    db_configured = bool(getattr(args, 'db_name', None))
    if db_configured:
        conn = th_get_db_connection(args, logger)

    # Xử lý rollback nếu được yêu cầu
    if getattr(args, 'rollback_csv', None):
        csv_path = args.rollback_csv
        if os.path.isdir(csv_path):
            import glob
            csv_files = glob.glob(os.path.join(csv_path, 'th_report_*.csv'))

            filestore_parent = os.path.dirname(args.filestore)
            if filestore_parent and os.path.abspath(filestore_parent) != os.path.abspath(csv_path):
                csv_files.extend(glob.glob(os.path.join(filestore_parent, 'th_report_*.csv')))

            if not csv_files:
                logger.error(f"Không tìm thấy file báo cáo th_report_*.csv nào tại {csv_path}.")
                if conn:
                    conn.close()
                sys.exit(1)

            csv_files.sort(key=os.path.getmtime, reverse=True)
            csv_path = csv_files[0]
            logger.info(f"Tự động chọn file báo cáo mới nhất để rollback: {csv_path}")

        th_rollback_from_csv(csv_path, args.filestore, conn, logger, backup_dir=getattr(args, 'backup_dir', None))
        if conn:
            conn.close()
        return

    logger.info("=" * 60)
    logger.info(f"  TH IMAGE OPTIMIZER - Chuyển sang WebP Lossy")
    logger.info(f"  Thời gian: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # Validate đường dẫn filestore
    filestore_path = Path(args.filestore)
    if not filestore_path.exists():
        logger.error(f"Thư mục filestore không tồn tại: {args.filestore}")
        if conn:
            conn.close()
        sys.exit(1)

    # Tải danh sách store_fname hệ thống cần loại trừ (tránh lỗi xung đột khi update module/menu)
    excluded_store_fnames = set()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT store_fname 
                    FROM ir_attachment 
                    WHERE res_model IN ('ir.ui.menu', 'ir.module.module', 'payment.icon', 'ir.ui.view', 'payment.provider', 'approval.category', 'gamification.karma.rank', 'gamification.badge', 'lunch.product.category', 'res.lang', 'chatbot.script', 'res.company', 'theme.ir.attachment', 'spreadsheet.template', 'product.product', 'product.template')
                      AND store_fname IS NOT NULL;
                """)
                rows = cur.fetchall()
                excluded_store_fnames = {row[0] for row in rows}
            if excluded_store_fnames:
                logger.info(f"Đã tải danh sách {len(excluded_store_fnames)} tệp đính kèm hệ thống (menu, module, payment, template...) để loại trừ.")
        except Exception as e:
            logger.warning(f"Không thể tải danh sách tệp đính kèm hệ thống để loại trừ: {e}")

    # Kiểm tra Pillow có WebP support
    th_detect_tools(logger)

    # Đọc danh sách file
    if getattr(args, 'csv', None):
        file_list = th_read_csv_file_list(args.csv, logger)
    elif conn:
        logger.info(f"Kết nối DB thành công. Truy vấn ir_attachment trong vòng {args.days_back} ngày...")
        limit_val = getattr(args, 'number_file', None)
        file_list = th_get_files_from_db(conn, args.days_back, logger, limit=limit_val)
    else:
        logger.info("Không có CSV và không kết nối DB, quét trực tiếp filestore...")
        file_list = th_scan_filestore_directory(args.filestore, logger)

    # Lọc chỉ giữ PNG/JPEG và loại trừ các file hệ thống
    filtered = []
    skipped_unsupported = 0
    skipped_system = 0
    for file_info in file_list:
        if file_info['store_fname'] in excluded_store_fnames:
            skipped_system += 1
            logger.debug(f"Loại trừ file hệ thống (menu/module/payment): {file_info['store_fname']}")
            continue

        if file_info['mimetype'] in TH_SUPPORTED_MIME_TYPES:
            filtered.append(file_info)
        else:
            skipped_unsupported += 1
            logger.debug(f"Bỏ qua định dạng không hỗ trợ: {file_info['store_fname']} [{file_info['mimetype']}]")
    file_list = filtered

    # Giới hạn số file nếu được cấu hình
    if getattr(args, 'number_file', None) and args.number_file > 0:
        file_list = file_list[:args.number_file]

    logger.info(f"Sau lọc: {len(file_list)} file cần xử lý")
    if skipped_system:
        logger.info(f"Đã loại trừ {skipped_system} file hệ thống (menu/module/payment/view)")
    if skipped_unsupported:
        logger.info(f"Đã bỏ qua {skipped_unsupported} file định dạng không hỗ trợ")

    if not file_list:
        logger.info("Không có file nào cần xử lý. Thoát.")
        if conn:
            conn.close()
        return

    # Cấu hình nén
    config = {
        'webp_quality': args.webp_quality,
        'webp_method': args.webp_method,
        'min_file_size': args.min_size,
        'max_error_rate': getattr(args, 'max_error_rate', 0.05),
        'force_webp': getattr(args, 'force_webp', False),
    }

    # Tạo thư mục backup
    backup_dir = None
    if args.backup and not args.dry_run:
        if getattr(args, 'backup_dir', None):
            backup_base = os.path.abspath(args.backup_dir)
            backup_dir = os.path.join(backup_base, f'_th_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}')
        else:
            backup_dir = os.path.abspath(
                os.path.join(args.filestore, f'_th_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}')
            )
        os.makedirs(backup_dir, exist_ok=True)
        logger.info(f"Thư mục backup: {backup_dir}")

    # Khởi tạo bộ đếm kết quả
    results = {
        'total_files': len(file_list),
        'processed': 0,
        'compressed': 0,
        'skipped': 0,
        'errors': 0,
        'total_original_size': 0,
        'total_new_size': 0,
        'by_source': {
            'image/png': {'count': 0, 'original': 0, 'compressed': 0},
            'image/jpeg': {'count': 0, 'original': 0, 'compressed': 0},
        },
    }

    # SQL updates (dự phòng khi không có kết nối DB trực tiếp)
    sql_updates = []

    # Dữ liệu báo cáo CSV chi tiết
    detail_rows = []

    # Tránh xử lý trùng cùng một store_fname
    processed_store_fnames = set()

    for idx, file_info in enumerate(file_list, 1):
        # Kiểm tra tỷ lệ lỗi - dừng khẩn cấp nếu vượt ngưỡng
        total_attempted = results['compressed'] + results['skipped'] + results['errors']
        if total_attempted >= 10:
            error_rate = results['errors'] / total_attempted
            if error_rate > config['max_error_rate']:
                logger.error(f"\n==========================================")
                logger.error(f"DỪNG KHẨN CẤP: Tỷ lệ lỗi quá cao ({error_rate * 100:.2f}% > {config['max_error_rate'] * 100:.2f}%).")
                logger.error(f"Đã cố gắng xử lý {total_attempted} file nhưng có {results['errors']} file lỗi.")
                logger.error(f"==========================================\n")

                # Xuất CSV rồi tự động rollback
                report_dir = getattr(args, 'backup_dir', None) or os.path.dirname(args.filestore)
                report_path = th_write_csv_report(detail_rows, report_dir, logger)

                if not args.dry_run and report_path and os.path.exists(report_path):
                    logger.info("Bắt đầu quy trình tự động ROLLBACK...")
                    th_rollback_from_csv(report_path, args.filestore, conn, logger, backup_dir=getattr(args, 'backup_dir', None))
                    logger.info("Tự động ROLLBACK hoàn tất.")

                if conn:
                    conn.close()
                sys.exit(1)

        attachment_id = file_info.get('id')
        store_fname = file_info['store_fname']
        mimetype = file_info['mimetype']
        file_path = filestore_path / store_fname

        # store_fname giữ nguyên (file WebP ghi đè vào cùng đường dẫn)
        target_store_fname = store_fname
        target_path = filestore_path / target_store_fname

        original_checksum = file_info.get('original_checksum')

        # Bỏ qua nếu store_fname đã được xử lý trước đó
        if store_fname in processed_store_fnames:
            logger.debug(f"[{idx}/{len(file_list)}] BỎ QUA (trùng lặp đã xử lý): {store_fname}")
            results['skipped'] += 1
            detail_rows.append({
                'attachment_id': attachment_id or '',
                'store_fname': store_fname,
                'new_store_fname': target_store_fname,
                'mimetype': mimetype,
                'original_size': 0,
                'new_size': 0,
                'original_checksum': original_checksum or '',
                'backup_path': '',
                'saved': 0,
                'saved_pct': 0,
                'status': 'SKIP_DUPLICATE_STORE_FNAME',
            })
            continue

        # Kiểm tra file tồn tại
        if not file_path.exists():
            logger.warning(f"[{idx}/{len(file_list)}] KHÔNG TÌM THẤY: {store_fname}")
            results['errors'] += 1
            detail_rows.append({
                'attachment_id': attachment_id or '',
                'store_fname': store_fname,
                'new_store_fname': target_store_fname,
                'mimetype': mimetype,
                'original_size': 0,
                'new_size': 0,
                'original_checksum': original_checksum or '',
                'backup_path': '',
                'saved': 0,
                'saved_pct': 0,
                'status': 'FILE_NOT_FOUND',
            })
            continue

        original_size = os.path.getsize(file_path)
        results['total_original_size'] += original_size

        if not original_checksum:
            try:
                with open(file_path, 'rb') as f_orig:
                    original_checksum = hashlib.sha1(f_orig.read()).hexdigest()
            except Exception:
                original_checksum = ''

        # Bỏ qua file quá nhỏ
        if original_size < config['min_file_size']:
            logger.debug(f"[{idx}/{len(file_list)}] BỎ QUA (nhỏ): {store_fname} ({th_format_size(original_size)})")
            results['skipped'] += 1
            results['total_new_size'] += original_size
            detail_rows.append({
                'attachment_id': attachment_id or '',
                'store_fname': store_fname,
                'new_store_fname': target_store_fname,
                'mimetype': mimetype,
                'original_size': original_size,
                'new_size': original_size,
                'original_checksum': original_checksum,
                'backup_path': '',
                'saved': 0,
                'saved_pct': 0,
                'status': 'SKIP_SMALL',
            })
            continue

        logger.debug(f"[{idx}/{len(file_list)}] Xử lý: {store_fname} ({th_format_size(original_size)}) [{mimetype}]")

        # Chế độ dry-run: chỉ thử convert, không ghi đè
        if args.dry_run:
            success, tmp_path, orig_sz, new_sz = th_compress_file(
                str(file_path), mimetype, config, logger
            )
            if success:
                saved = orig_sz - new_sz
                pct = (saved / orig_sz) * 100 if orig_sz > 0 else 0
                logger.debug(f"  [DRY-RUN] Có thể convert: {th_format_size(orig_sz)} -> {th_format_size(new_sz)} (giảm {pct:.1f}%)")
                results['compressed'] += 1
                results['total_new_size'] += new_sz
                detail_rows.append({
                    'attachment_id': attachment_id or '',
                    'store_fname': store_fname,
                    'new_store_fname': target_store_fname,
                    'mimetype': mimetype,
                    'original_size': orig_sz,
                    'new_size': new_sz,
                    'original_checksum': original_checksum,
                    'backup_path': '',
                    'saved': saved,
                    'saved_pct': round(pct, 1),
                    'status': 'CAN_CONVERT_WEBP',
                })
            else:
                logger.debug(f"  [DRY-RUN] Không thể convert hiệu quả hơn")
                results['skipped'] += 1
                results['total_new_size'] += original_size
                detail_rows.append({
                    'attachment_id': attachment_id or '',
                    'store_fname': store_fname,
                    'new_store_fname': target_store_fname,
                    'mimetype': mimetype,
                    'original_size': original_size,
                    'new_size': original_size,
                    'original_checksum': original_checksum,
                    'backup_path': '',
                    'saved': 0,
                    'saved_pct': 0,
                    'status': 'SKIP_INEFFICIENT',
                })

            # Dọn dẹp file tạm dry-run
            if tmp_path and os.path.exists(tmp_path):
                os.remove(tmp_path)

            results['processed'] += 1
            continue

        # Chạy thật: convert sang WebP
        success, tmp_path, orig_sz, new_sz = th_compress_file(
            str(file_path), mimetype, config, logger
        )

        if success and tmp_path:
            saved = orig_sz - new_sz
            pct = (saved / orig_sz) * 100 if orig_sz > 0 else 0

            # Bước 1: Backup file gốc
            actual_backup_path = None
            rel_backup_path = None
            if args.backup:
                actual_backup_path, rel_backup_path = th_backup_source_file(str(file_path), backup_dir, logger=logger)
                if not actual_backup_path:
                    logger.error(f"Thất bại tạo backup cho file: {store_fname}. Bỏ qua file này để tránh mất mát dữ liệu.")
                    results['errors'] += 1
                    results['total_new_size'] += original_size
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                    continue

            # Bước 2: Thay thế file vật lý bằng file WebP
            replace_success = th_replace_file_inplace(
                str(target_path),
                tmp_path,
                backup_dir=backup_dir,
                logger=logger,
            )

            if replace_success:
                # Tính checksum file WebP mới
                try:
                    with open(str(target_path), 'rb') as f_new:
                        new_checksum = hashlib.sha1(f_new.read()).hexdigest()
                except Exception as e:
                    logger.error(f"Không thể tính checksum file mới cho {store_fname}: {e}")
                    new_checksum = ''

                db_update_success = True

                # Bước 3: Cập nhật database (nếu có kết nối DB)
                if conn:
                    db_update_success = th_update_db_attachment(
                        conn,
                        store_fname,
                        target_store_fname,
                        new_checksum,
                        new_sz,
                        logger
                    )

                    if not db_update_success:
                        # DB update thất bại: rollback file vật lý ngay lập tức
                        logger.error(f"Cập nhật DB thất bại cho {store_fname}. Thực hiện hoàn tác file vật lý...")
                        try:
                            if actual_backup_path and os.path.exists(actual_backup_path):
                                os.makedirs(file_path.parent, exist_ok=True)
                                shutil.copy2(actual_backup_path, file_path)
                                logger.info(f"Hoàn tác file vật lý thành công cho {store_fname}.")
                            else:
                                logger.critical(f"KHÔNG THỂ HOÀN TÁC cho {store_fname} vì không tìm thấy file backup!")
                        except Exception as ex:
                            logger.critical(f"Hoàn tác file vật lý thất bại cho {store_fname}: {ex}")

                        results['errors'] += 1
                        results['total_new_size'] += original_size
                        continue

                if db_update_success:
                    logger.debug(f"Hoàn tất convert: {store_fname} ({th_format_size(orig_sz)} -> {th_format_size(new_sz)}, giảm {pct:.1f}%)")
                    results['compressed'] += 1

                    # Cập nhật thống kê theo nguồn gốc
                    src_key = 'image/jpeg' if mimetype in ('image/jpeg', 'image/jpg') else mimetype
                    if src_key in results['by_source']:
                        results['by_source'][src_key]['count'] += 1
                        results['by_source'][src_key]['original'] += orig_sz
                        results['by_source'][src_key]['compressed'] += new_sz

                    results['total_new_size'] += new_sz

                    # Sinh SQL backup (khi không kết nối DB trực tiếp)
                    if not conn:
                        sql, _ = th_generate_sql_update(
                            store_fname,
                            target_store_fname,
                            str(target_path),
                            logger,
                        )
                        if sql:
                            sql_updates.append(sql)

                    detail_rows.append({
                        'attachment_id': attachment_id or '',
                        'store_fname': store_fname,
                        'new_store_fname': target_store_fname,
                        'mimetype': mimetype,
                        'original_size': orig_sz,
                        'new_size': new_sz,
                        'original_checksum': original_checksum,
                        'backup_path': rel_backup_path or '',
                        'saved': saved,
                        'saved_pct': round(pct, 1),
                        'status': 'CONVERTED_WEBP',
                    })
                    processed_store_fnames.add(store_fname)
            else:
                logger.error(f"Lỗi thay thế file vật lý cho {store_fname}")
                results['errors'] += 1
                results['total_new_size'] += original_size
        else:
            # Convert không thành công hoặc dung lượng không giảm
            results['skipped'] += 1
            results['total_new_size'] += original_size

            detail_rows.append({
                'attachment_id': attachment_id or '',
                'store_fname': store_fname,
                'new_store_fname': target_store_fname,
                'mimetype': mimetype,
                'original_size': original_size,
                'new_size': original_size,
                'original_checksum': original_checksum,
                'backup_path': '',
                'saved': 0,
                'saved_pct': 0,
                'status': 'SKIP_INEFFICIENT',
            })

        results['processed'] += 1

    th_print_report(results, logger)

    if conn:
        conn.close()

    # Xác định thư mục lưu báo cáo
    report_dir = getattr(args, 'backup_dir', None)
    if not report_dir:
        report_dir = os.path.dirname(args.filestore)

    # Xuất SQL script nếu không kết nối DB trực tiếp
    if sql_updates and not args.dry_run and not conn:
        if report_dir:
            try:
                os.makedirs(report_dir, exist_ok=True)
            except Exception:
                pass
        sql_file = os.path.join(
            report_dir or '.',
            f'th_update_attachments_{datetime.now().strftime("%Y%m%d_%H%M%S")}.sql'
        )
        try:
            with open(sql_file, 'w', encoding='utf-8') as f:
                f.write("-- ==============================================\n")
                f.write("-- TH Image Optimizer - SQL Update Script (WebP)\n")
                f.write(f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"-- Total updates: {len(sql_updates)}\n")
                f.write("-- ==============================================\n")
                f.write("BEGIN;\n\n")
                for sql in sql_updates:
                    f.write(sql + "\n")
                f.write("\nCOMMIT;\n")
            logger.info(f"\nSQL update script đã lưu: {sql_file}")
            logger.info(f"Chạy lệnh sau để cập nhật database Odoo:")
            logger.info(f"  psql -U odoo -d <database_name> -f {sql_file}")
        except Exception:
            sql_file = os.path.join(os.path.dirname(__file__), 'th_update_attachments.sql')
            with open(sql_file, 'w', encoding='utf-8') as f:
                f.write("BEGIN;\n\n")
                for sql in sql_updates:
                    f.write(sql + "\n")
                f.write("\nCOMMIT;\n")
            logger.info(f"\nSQL update script đã lưu: {sql_file}")

    # Xuất báo cáo chi tiết CSV
    if detail_rows:
        th_write_csv_report(detail_rows, report_dir, logger)

    logger.info("\nHoàn tất!")


# PARSE ARGUMENTS
def th_parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='TH Image Optimizer - Chuyển ảnh PNG/JPEG sang WebP lossy cho Odoo filestore',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Dry-run (no changes)
  python3 th_image_optimizer.py --filestore /var/lib/odoo/filestore/mydb --dry-run

  # Convert with backup, using CSV list
  python3 th_image_optimizer.py --filestore /var/lib/odoo/filestore/mydb --csv data.csv --backup

  # Convert via DB connection (auto-fetch file list)
  python3 th_image_optimizer.py --filestore /path/to/filestore --db-name mydb --days-back 30

  # Use JSON config file
  python3 th_image_optimizer.py --filestore /path/to/filestore --config th_image_optimizer_config.json

  # Rollback from CSV report
  python3 th_image_optimizer.py --filestore /path/to/filestore --rollback-csv th_report_20240101_120000.csv
        """,
    )

    parser.add_argument(
        '--filestore', '-f',
        required=True,
        help='Đường dẫn thư mục filestore Odoo (ví dụ: /var/lib/odoo/filestore/mydb)',
    )
    parser.add_argument(
        '--config',
        help='Đường dẫn file cấu hình JSON',
    )
    parser.add_argument(
        '--db-host',
        default='localhost',
        help='Host PostgreSQL (mặc định: localhost)',
    )
    parser.add_argument(
        '--db-port',
        type=int,
        default=5432,
        help='Port PostgreSQL (mặc định: 5432)',
    )
    parser.add_argument(
        '--db-name',
        help='Tên database Odoo cần kết nối',
    )
    parser.add_argument(
        '--db-user',
        default='odoo',
        help='User PostgreSQL (mặc định: odoo)',
    )
    parser.add_argument(
        '--db-password',
        default='',
        help='Password PostgreSQL (mặc định: rỗng)',
    )
    parser.add_argument(
        '--days-back',
        type=int,
        default=3,
        help='Quét lùi N ngày gần nhất từ database (mặc định: 3)',
    )
    parser.add_argument(
        '--number-file',
        type=int,
        help='Số lượng file tối đa cần xử lý',
    )
    parser.add_argument(
        '--max-error-rate',
        type=float,
        default=0.05,
        help='Tỷ lệ lỗi tối đa cho phép trước khi dừng khẩn cấp (mặc định: 0.05 = 5%%)',
    )
    parser.add_argument(
        '--rollback-csv',
        nargs='?',
        const='.',
        help='Đường dẫn file CSV báo cáo để thực hiện rollback (không có tham số = tìm file mới nhất trong thư mục hiện tại)',
    )
    parser.add_argument(
        '--csv', '-c',
        help='File CSV chứa danh sách store_fname và mimetype (từ ir_attachment)',
    )
    parser.add_argument(
        '--dry-run', '-d',
        action='store_true',
        help='Chạy thử - chỉ báo cáo kết quả, không thay đổi file nào',
    )
    parser.add_argument(
        '--backup', '-b',
        action='store_true',
        default=True,
        help='Tạo backup file gốc trước khi xử lý (mặc định: bật)',
    )
    parser.add_argument(
        '--no-backup',
        action='store_true',
        help='Không tạo backup (nguy hiểm - chỉ dùng khi đã có backup riêng)',
    )
    parser.add_argument(
        '--backup-dir',
        help='Đường dẫn thư mục lưu trữ backup',
    )
    parser.add_argument(
        '--webp-quality',
        type=int,
        default=82,
        help='Chất lượng WebP lossy 0-100 (mặc định: 82)',
    )
    parser.add_argument(
        '--webp-method',
        type=int,
        default=4,
        choices=range(0, 7),
        help='Method WebP 0-6: cao hơn = chậm hơn nhưng nén tốt hơn (mặc định: 4)',
    )
    parser.add_argument(
        '--min-size',
        type=int,
        default=1024,
        help='Bỏ qua file nhỏ hơn N bytes (mặc định: 1024 = 1KB)',
    )
    parser.add_argument(
        '--force-webp',
        action='store_true',
        help='Ép buộc chuyển sang WebP kể cả khi dung lượng không giảm',
    )
    parser.add_argument(
        '--log-file', '-l',
        help='Ghi log ra file (ví dụ: optimizer.log)',
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Hiển thị thông tin chi tiết (debug)',
    )

    args = parser.parse_args()

    # Logger tạm thời để ghi log khi tải config
    temp_logger = logging.getLogger('th_image_optimizer_temp')
    if not temp_logger.handlers:
        import io
        utf8_stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        temp_logger.addHandler(logging.StreamHandler(utf8_stdout))
    temp_logger.setLevel(logging.INFO)

    if args.config:
        args = th_load_config(args.config, args, temp_logger)

    # no-backup ghi đè backup
    if args.no_backup:
        args.backup = False

    return args


# ENTRY POINT
if __name__ == '__main__':
    args = th_parse_args()
    th_run_optimizer(args)
