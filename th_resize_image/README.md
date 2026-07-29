# TH Image Optimizer - Odoo Filestore

Công cụ tối ưu dung lượng ảnh trong Odoo filestore bằng cách **chuyển đổi ảnh PNG/JPEG sang định dạng WebP lossy** để tiết kiệm dung lượng lưu trữ trên môi trường production.

## Tổng quan

Tool này thực hiện quét các file hình ảnh trong Odoo filestore (hoặc từ danh sách file CSV), chuyển đổi chúng sang định dạng **WebP lossy** (có nén hao hao chất lượng nhưng giảm tối đa dung lượng), cập nhật lại file vật lý và cơ sở dữ liệu Odoo để đảm bảo hệ thống Odoo hoạt động bình thường với định dạng mới.

## Nguyên lý hoạt động

- **Truy vấn danh sách attachment**: Tool kết nối cơ sở dữ liệu PostgreSQL của Odoo để lấy ra danh sách file attachment cần xử lý (lọc theo số ngày gần nhất `--days-back`, số lượng tối đa `--number-file`...).
- **Xử lý ảnh**: Chỉ xử lý các file ảnh thuộc định dạng `image/png`, `image/jpeg`, `image/jpg`. Tự động bỏ qua các định dạng khác như SVG, ICO hoặc các file lỗi.
- **Nén & Chuyển đổi sang WebP**: Sử dụng thư viện Pillow để chuyển đổi ảnh sang định dạng WebP với cấu hình chất lượng (`--webp-quality`) và thuật toán tối ưu (`--webp-method`).
- **So sánh dung lượng**: Chỉ áp dụng định dạng WebP mới nếu file sau khi xử lý **nhỏ hơn file gốc**. Nếu không nhỏ hơn, tool sẽ giữ nguyên file gốc để đảm bảo tối ưu nhất.
- **Cập nhật dữ liệu Odoo**: Tool tạo file script SQL update để cập nhật các cột của bảng `ir_attachment`:
  - `store_fname` (đường dẫn lưu trữ mới)
  - `db_datas_fname` (tên file mới với đuôi `.webp`)
  - `mimetype` (cập nhật thành `image/webp`)
  - `checksum` (mã checksum SHA1 mới)
  - `file_size` (dung lượng file mới thực tế)
  Đồng thời tự động thực thi cập nhật trực tiếp vào cơ sở dữ liệu nếu có kết nối DB.
- **Rollback an toàn**: Ghi nhận trạng thái xử lý của từng file vào file báo cáo CSV (`th_report_*.csv`). File này đóng vai trò làm dữ liệu đầu vào để khôi phục lại trạng thái ban đầu của cả file vật lý và database (rollback) nếu có sự cố xảy ra.

## Cài đặt

### Ubuntu / Debian

Chỉ cần cài đặt Python 3 và thư viện Pillow (thư viện xử lý ảnh của Python có sẵn hỗ trợ WebP):

```bash
python3 -m pip install Pillow psycopg2-binary
```
> [!NOTE]
> `psycopg2-binary` cần thiết nếu bạn muốn kết nối trực tiếp đến PostgreSQL của Odoo.

### Windows

```powershell
pip install Pillow psycopg2-binary
```

## Sử dụng

### 1. Chạy thử (Dry-run)

Chạy thử để kiểm tra danh sách file sẽ xử lý mà không làm thay đổi bất kỳ dữ liệu hay file nào trên hệ thống:

```bash
python th_image_optimizer.py --filestore /var/lib/odoo/filestore/mydb --db-name mydb --dry-run
```

### 2. Chạy thật với cấu hình mặc định (Quét từ DB)

Quét và tối ưu các ảnh được tạo/sửa đổi trong 30 ngày gần đây, có tự động backup file gốc:

```bash
python th_image_optimizer.py --filestore /var/lib/odoo/filestore/mydb --db-name mydb --days-back 30 --backup
```

### 3. Chạy thật qua danh sách file CSV

Nếu không muốn kết nối DB trực tiếp lúc quét, bạn có thể truyền danh sách file qua file CSV:

```bash
python th_image_optimizer.py --filestore /var/lib/odoo/filestore/mydb --csv data.csv --backup
```

### 4. Tùy chỉnh chất lượng WebP

Bạn có thể cấu hình chất lượng ảnh WebP (mặc định là 82) và method tối ưu (0-6, mặc định là 4):

```bash
python th_image_optimizer.py --filestore /var/lib/odoo/filestore/mydb --db-name mydb --webp-quality 80 --webp-method 5
```

### 5. Sử dụng file cấu hình JSON

Để tránh phải gõ nhiều tham số CLI, bạn có thể truyền đường dẫn file cấu hình JSON:

```bash
python th_image_optimizer.py --filestore /var/lib/odoo/filestore/mydb --config th_image_optimizer_config.json
```

### 6. Khôi phục (Rollback) từ phiên chạy trước

Nếu gặp lỗi hoặc muốn hoàn tác các thay đổi trên cả database và file vật lý, sử dụng tham số `--rollback-csv` trỏ tới file báo cáo CSV được sinh ra sau phiên chạy đó:

```bash
python th_image_optimizer.py --filestore /var/lib/odoo/filestore/mydb --rollback-csv th_report_20260616_120000.csv
```
> [!TIP]
> Nếu không truyền tên file cụ thể sau `--rollback-csv`, tool sẽ tự động tìm file báo cáo CSV mới nhất trong thư mục chạy tool để thực hiện rollback.

## Tham số chính

| Tham số | Mặc định | Mô tả |
|---------|----------|-------|
| `--filestore, -f` | bắt buộc | Đường dẫn thư mục filestore Odoo |
| `--config` | tùy chọn | Đường dẫn file cấu hình JSON chứa thông tin database và tham số tối ưu |
| `--db-host` | localhost | Host PostgreSQL |
| `--db-port` | 5432 | Port PostgreSQL |
| `--db-name` | tùy chọn | Tên database Odoo cần kết nối (bắt buộc nếu không dùng `--csv`) |
| `--db-user` | odoo | User PostgreSQL |
| `--db-password` | - | Mật khẩu PostgreSQL |
| `--days-back` | 3 | Quét lùi N ngày gần nhất từ database |
| `--number-file` | - | Số lượng file tối đa cần quét và xử lý |
| `--max-error-rate` | 0.05 | Tỷ lệ lỗi tối đa cho phép trước khi dừng khẩn cấp (khi dừng khẩn cấp, hệ thống tự động rollback toàn bộ các file đã xử lý trong phiên chạy hiện tại) |
| `--rollback-csv` | - | Thực hiện rollback từ file báo cáo CSV |
| `--csv, -c` | tùy chọn | File CSV chứa danh sách `store_fname` + `mimetype` (thay thế kết nối DB khi quét) |
| `--dry-run, -d` | off | Chạy thử - chỉ báo cáo kết quả, không thay đổi file hay DB |
| `--backup, -b` | on | Tạo backup file gốc trước khi xử lý |
| `--no-backup` | off | Không tạo backup (nguy hiểm) |
| `--backup-dir` | - | Đường dẫn thư mục lưu trữ backup (mặc định lưu tại thư mục hiện hành) |
| `--webp-quality` | 82 | Chất lượng WebP lossy (0-100) |
| `--webp-method` | 4 | Mức độ tối ưu thuật toán WebP (0-6) |
| `--min-size` | 1024 | Bỏ qua các file ảnh có dung lượng nhỏ hơn N bytes |
| `--log-file, -l` | - | Đường dẫn ghi log ra file |
| `--verbose, -v` | off | Hiển thị thông tin log chi tiết (debug) |

## Cấu trúc file cấu hình JSON

Dưới đây là mẫu cấu trúc của file `th_image_optimizer_config.json`:

```json
{
  "database": {
    "host": "localhost",
    "port": 5432,
    "name": "Test",
    "user": "admin",
    "password": "admin"
  },
  "optimizer": {
    "webp_quality": 82,
    "webp_method": 4,
    "min_size": 1024,
    "days_back": 1000,
    "number_file": 1000,
    "backup": true,
    "max_error_rate": 0.05,
    "log_file": "optimizer.log",
    "backup_dir": "./backup"
  }
}
```

## Kết quả đầu ra (Output)

Mỗi phiên chạy thành công (hoặc thất bại phải dừng) sẽ tạo ra các file lưu trữ sau:
1. **Báo cáo log trên terminal**: Trạng thái chi tiết của từng bước chạy.
2. **File CSV chi tiết** (`th_report_*.csv`): Chứa chi tiết so sánh dung lượng trước/sau, đường dẫn file, mã checksum cũ/mới và trạng thái thành công/thất bại của từng file. File này dùng để chạy `--rollback-csv`.
3. **SQL update script** (`th_update_attachments_*.sql`): Chứa các câu lệnh SQL UPDATE để đồng bộ database Odoo (được sinh ra để backup hoặc kiểm tra lại).
4. **Thư mục backup** (`_th_backup_*` hoặc cấu hình qua `backup_dir`): Lưu giữ file ảnh gốc phục vụ khôi phục khi cần.

## Lưu ý quan trọng

> [!WARNING]
> - **Chạy thử trước**: Luôn chạy với `--dry-run` trước khi thực hiện tối ưu thật để kiểm tra số lượng file sẽ xử lý và độ chính xác của cấu hình.
> - **Giữ backup an toàn**: Mặc định chế độ backup luôn bật. Không nên tắt backup (`--no-backup`) trên production trừ khi bạn có giải pháp sao lưu hệ thống Odoo độc lập trước đó.
> - **Chạy vào giờ thấp điểm**: Quá trình chuyển đổi ảnh và cập nhật DB có thể tốn tài nguyên I/O và CPU. Khuyến nghị chạy vào giờ thấp điểm hoặc tạm dừng dịch vụ Odoo nếu lượng file xử lý rất lớn.
> - **WebP so sánh dung lượng**: Chỉ thay thế định dạng WebP nếu dung lượng file sau nén thực sự nhỏ hơn file gốc. Nếu chất lượng WebP lossy đặt quá cao hoặc ảnh quá nhỏ khiến file WebP lớn hơn, tool sẽ tự động giữ nguyên file gốc.
