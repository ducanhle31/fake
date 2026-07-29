.. _abs_approvals_module:

Module Phê duyệt (th_approvals)
=====================

Tổng quan
---------

**Kế thừa module**:

- ``approvals``

**Mục tiêu**:

Module ``th_approvals`` được kế thừa và mở rộng các chức năng quản lý phê duyệt trong module gốc ``approvals`` của Odoo.
Module này bổ sung các tính năng như quản lý lĩnh vực phê duyệt, template tải xuống, theo dõi trạng thái hoàn thành, phân quyền theo cấp bậc quản lý, và cải tiến quy trình phê duyệt với nhiều tùy chọn trạng thái mới.

Chức năng chỉnh sửa
------------------

1. Quản lý danh mục phê duyệt (ApprovalCategory)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Model kế thừa**:

- ``approval.category`` (từ module gốc ``approvals``)

**Mục đích kế thừa**:

- Mở rộng model ``approval.category`` để thêm các trường hỗ trợ template tải xuống, liên kết với lĩnh vực phê duyệt, và tùy chỉnh quy trình tạo yêu cầu mới.
- Tự động cập nhật danh sách người phê duyệt trong các yêu cầu hiện có khi thay đổi cấu hình danh mục.

**Logic hoặc hàm thay đổi**:

- **Hàm ghi đè/thay đổi**:
  - ``create_new_request``: Ghi đè hàm gốc để tự động gán lĩnh vực phê duyệt và thiết lập context mặc định cho yêu cầu mới.
  - ``write``: Ghi đè để đồng bộ hóa danh sách người phê duyệt trong tất cả yêu cầu liên quan khi cập nhật ``approver_ids``, giữ nguyên trạng thái phê duyệt hiện tại.

**View / Action / Menu**:

- **Views**:
  - ``approval_category_view_form_inherit``: Form view kế thừa, thêm trường ``th_template``, ``th_template_name``, và ``th_sector_id``.
  - ``approval_category_kanban_inherit``: Kanban view kế thừa, thay đổi nút "Yêu cầu mới" để sử dụng hàm ``create_new_request`` tùy chỉnh.
  - ``th_approval_sector_search``: Search view với search panel theo lĩnh vực phê duyệt.

- **Actions**:
  - ``approval_category_of_section_action_new_request``: Hiển thị danh mục phê duyệt theo lĩnh vực cụ thể.

2. Quản lý yêu cầu phê duyệt (ApprovalRequest)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Model kế thừa**:

- ``approval.request`` (từ module gốc ``approvals``)

**Mục đích kế thừa**:

- Mở rộng model ``approval.request`` để thêm trạng thái "Hoàn thành" và "Huỷ", hỗ trợ tải template, liên kết với lĩnh vực phê duyệt, và cải tiến quy trình phê duyệt với kiểm tra quản lý bắt buộc.
- Thêm tracking cho các trường quan trọng và tùy chỉnh thứ tự hiển thị.

**Logic hoặc hàm thay đổi**:

- **Hàm ghi đè/thay đổi**:
  - ``_onchange_th_sector_id``: Hàm onchange để reset danh mục khi thay đổi lĩnh vực phê duyệt.
  - ``action_download_template``: Hàm mới để tải xuống template từ danh mục phê duyệt.
  - ``th_action_mark_completed``: Hàm mới để đánh dấu yêu cầu hoàn thành.
  - ``action_confirm``: Ghi đè để bổ sung kiểm tra quản lý bắt buộc cho nhân viên không thuộc nhóm external user.
  - ``write``: Ghi đè để ghi log thay đổi mô tả (reason) vào chatter.

**View / Action / Menu**:

- **Views**:
  - ``approval_request_view_form_inherit``: Form view kế thừa, thêm nút "Download Template", "Hoàn thành", trường ``th_sector_id``, và tùy chỉnh domain cho ``category_id``.

- **Actions**:
  - ``th_base_group_user_all_request_approval_action``: Hiển thị tất cả yêu cầu phê duyệt mà người dùng hiện tại là người phê duyệt.

- **Menus**:
  - ``All approval``: Menu hiển thị tất cả yêu cầu phê duyệt của người dùng.

3. Quản lý lĩnh vực phê duyệt (ThApprovalSector)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Model mới**:

- ``th.approval.sector``

**Mục đích**:

- Tạo model mới để quản lý các lĩnh vực phê duyệt khác nhau, giúp phân loại và tổ chức các danh mục phê duyệt theo từng lĩnh vực cụ thể.
- Hỗ trợ sắp xếp theo thứ tự và cung cấp giao diện kanban để dễ dàng truy cập các danh mục phê duyệt.

**Logic hoặc hàm chính**:

- **Hàm chính**:
  - ``th_action_view_category_to_request``: Hàm để chuyển đến danh sách danh mục phê duyệt của lĩnh vực hiện tại.

**View / Action / Menu**:

- **Views**:
  - ``th_approval_sector_tree_view``: Tree view cho quản lý lĩnh vực phê duyệt, hỗ trợ chỉnh sửa inline và sắp xếp.
  - ``th_approval_sector_kanban_view``: Kanban view hiển thị các lĩnh vực phê duyệt với action click để xem danh mục.

- **Actions**:
  - ``th_approval_sector_act_window``: Action hiển thị danh sách lĩnh vực phê duyệt.

- **Menus**:
  - ``Lĩnh vực phê duyệt``: Menu cấu hình lĩnh vực phê duyệt.

Hệ thống phân quyền
------------------

**Nhóm quyền mới**:

- ``th_approvals_external_user``: Người dùng phê duyệt bên ngoài hệ thống
- ``th_group_approval_manager_user``: Quản lý có thể xem tất cả phiếu của nhân viên trong phòng ban

**Quy tắc phân quyền**:

- ``th_approval_manager_user_rule``: Quy tắc cho phép quản lý xem yêu cầu phê duyệt của nhân viên cấp dưới (hỗ trợ đến 4 cấp quản lý).

**Quyền truy cập model**:

- ``th.approval.sector``: Tất cả người dùng có thể đọc, chỉ Administrator mới có thể tạo/sửa/xóa.

View / Action / Menu (Tổng quan)
-------------------------------

- **Views**:
  - ``approval_category_view_form_inherit``
  - ``approval_category_kanban_inherit``
  - ``th_approval_sector_search``
  - ``approval_request_view_form_inherit``
  - ``th_approval_sector_tree_view``
  - ``th_approval_sector_kanban_view``

- **Actions**:
  - ``approval_category_of_section_action_new_request``
  - ``th_base_group_user_all_request_approval_action``
  - ``th_approval_sector_act_window``

- **Menus**:
  - ``Lĩnh vực phê duyệt`` (Cấu hình)
  - ``All approval`` (Phê duyệt)
