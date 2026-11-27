# ITC Odoo 16 ERP (Pilot CI/CD)

## Cấu trúc thư mục
- `addons-th/`: Toàn bộ module nội bộ ITC (bắt buộc tiền tố `th_*`, bắt buộc tăng `version` trong `__manifest__.py` khi sửa).
- `addons-others/`: Module bên thứ 3 / OCA (miễn trừ tiền tố `th_*` và tăng version nội bộ).
- `.github/workflows/ci.yml`: CI Gate 2 tầng (Mức 1 `< 5p` trên mọi PR; Mức 2 DB Odoo sạch + Unit Tests trên PR vào `main`).
- `.github/workflows/deploy.yml`: CD triển khai theo Tag (`vYYYY.MM.DD[-d|-u|-s|-p]`) kèm backup DB & tự động rollback.

## Yêu cầu cấu hình máy chủ (Hướng A)
Trong `/etc/sam/<instance>.conf`, đảm bảo `addons_path` có 2 đường dẫn:
```ini
addons_path = ...,/opt/sam/instances/<instance>/addons/addons-th,/opt/sam/instances/<instance>/addons/addons-others
```

