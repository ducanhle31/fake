# Hướng dẫn migration sign (EE) → sign_oca

## Yêu cầu chung

- Module `sign` (EE) và `sign_oca` đã được cài trên database.
- Các file `migrate_cleanup.py` và `migrate.py` đã có trong thư mục module `sign_oca`.

---

## A. Chạy trên môi trường Local (Windows)

### 1. Mở PowerShell tại thư mục gốc Odoo

```powershell
cd D:\Ee\odoo-16.0+e.20230313
```

### 2. Chạy Odoo shell

```powershell
python odoo-bin shell -c odoo.conf --no-http --stop-after-init
```

### 3. Thực thi migration trong shell

```python
# Bước 1: cleanup — xóa data sign_oca cũ để migration sạch
>>> exec(open('D:/Ee/odoo-16.0+e.20230313/custom-addons/sign_oca/migrate_cleanup.py').read()); env.cr.commit()

# Bước 2: migration EE → sign_oca
>>> exec(open('D:/Ee/odoo-16.0+e.20230313/custom-addons/sign_oca/migrate.py').read()); env.cr.commit()

# Bước 3: thoát shell
>>> exit()
```

---

## B. Chạy trên server Samdev (Linux)

### 1. SSH vào server samdev

```bash
ssh <user>@<samdev-ip>
```

### 2. Di chuyển đến thư mục Odoo

```bash
cd /opt/ns1dev/odoo-base
```

### 3. Chạy Odoo shell

```bash
./odoo-bin shell -c samdev.conf -d ns1dev --no-http --stop-after-init
```

### 4. Thực thi migration trong shell

```python
# Bước 1: cleanup — xóa data sign_oca cũ (nếu có) để migration sạch
>>> exec(open('/opt/ns1dev/addons-th/sign_oca/migrate_cleanup.py').read()); env.cr.commit()

# Bước 2: migration EE → sign_oca
>>> exec(open('/opt/ns1dev/addons-th/sign_oca/migrate.py').read()); env.cr.commit()

# Bước 3: thoát shell
>>> exit()
```

---

## Kiểm tra sau khi migration

- Vào Odoo UI, menu **Sign → Templates** kiểm tra template đã được migrate.
- Menu **Sign → Requests** kiểm tra request và signatory data, trạng thái đã đúng.
- Nếu có request đã signed, kiểm tra file PDF đã được render chữ ký đúng chỗ (font size tự co khi text dài).

## Xử lý lỗi

- Lỗi module chưa cài: script sẽ báo `MissingError`, cần cài module rồi chạy lại.
- Chạy lại migration: chạy `migrate_cleanup.py` trước để xóa hết data sign_oca, rồi chạy `migrate.py` lại.
- Lỗi tại 1 request cụ thể: script sẽ log warning và bỏ qua, các request khác vẫn migrate bình thường.
