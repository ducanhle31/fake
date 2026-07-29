Module Đánh giá nhân viên (th_appraisals)
===========================================

Tổng quan
---------

**Kế thừa module**:

- ``hr_appraisal``

**Mục tiêu**:

Module ``th_appraisals`` được kế thừa và mở rộng các chức năng đánh giá nhân viên trong module gốc ``hr_appraisal`` của Odoo. Module này bổ sung các tính năng như quản lý loại đánh giá (appraisal type), chạy đánh giá (appraisal run), cải tiến quy trình phê duyệt với thêm trạng thái "QLTT đã xác nhận", và tùy chỉnh template phản hồi dựa trên loại đánh giá.

Chức năng chỉnh sửa
------------------

1. Quản lý đánh giá nhân viên (HrAppraisal)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Model kế thừa**:

- ``hr.appraisal`` (từ module gốc ``hr_appraisal``)

**Mục đích kế thừa**:

- Mở rộng model ``hr.appraisal`` để thêm các trường liên kết với loại đánh giá và chạy đánh giá .
- Cải tiến quy trình phê duyệt với trạng thái mới và quyền hạn kiểm soát.
- Tùy chỉnh template phản hồi dựa trên loại đánh giá thay vì chỉ dựa trên phòng ban.

**Logic hoặc hàm thay đổi**:

- **Hàm ghi đè/thay đổi**:
  - ``_onchange_employee_id``: Ghi đè để tự động gán quản lý trực tiếp và gián tiếp (parent và parent.parent) vào trường ``manager_ids``.
  - ``_compute_employee_feedback``: Ghi đè để ưu tiên sử dụng template từ ``hr_appraisal_type_id`` trước khi fallback về template của phòng ban hoặc công ty.
  - ``_compute_manager_feedback``: Ghi đè để ưu tiên sử dụng template từ ``hr_appraisal_type_id`` trước khi fallback về template của phòng ban hoặc công ty.
  - ``th_action_manager_confirm``: Hàm mới để chuyển trạng thái từ 'pending' sang 'manager_approved', hỗ trợ quy trình phê duyệt cấp quản lý.
  - ``_th_check_user``: Hàm computed mới để kiểm tra quyền của user hiện tại (có phải là manager hay có quyền hr_appraisal_manager).

**View / Action / Menu**:

- **Views**:
  - ``view_hr_appraisal_form_inherit``: Kế thừa form view để thêm trường ``hr_appraisal_type_id``, cập nhật trạng thái statusbar, thêm nút "QLTT xác nhận", và điều chỉnh điều kiện hiển thị các nút action.

2. Cấu hình hệ thống (ResConfigSettings)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Model kế thừa**:

- ``res.config.settings`` (từ module gốc ``hr_appraisal``)

**Logic hoặc hàm thay đổi**:

- Hiện tại chưa có logic cụ thể, chỉ kế thừa model để sẵn sàng mở rộng.

**View / Action / Menu**:

View / Action / Menu (Tổng quan)
-------------------------------

- **Views**:
  - ``view_hr_appraisal_form_inherit``: Kế thừa form view đánh giá
  - ``hr_appraisal_type_view_tree``: Tree view loại đánh giá
  - ``hr_appraisal_type_view_form``: Form view loại đánh giá
  - ``th_appraisal_run_view_tree``: Tree view lô đánh giá
  - ``th_appraisal_run_view_view_form``: Form view lô đánh giá

- **Actions**:
  - ``hr_appraisal_type_action``: Quản lý loại đánh giá
  - ``th_appraisal_run_action``: Quản lý lô đánh giá

- **Menus**:
  - ``hr_appraisal_type_categ``: Loại đánh giá (trong Configuration)
  - ``th_appraisal_run_menuitem``: Lô đánh giá (trong root menu)