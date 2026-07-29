Chi tiết chức năng
------------------

A. Chuyển phiếu hỗ trợ sang module Maintenance
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**1. Luồng hoạt động:**

- Trong form view phiếu hỗ trợ, trong phần thực hiện hiển thị chức năng Chuyển sang Sữa Chữa, người dùng có thể
  ấn vào để thực hiện hành động
- Khi ấn Chuyển sang sửa chữa, popup được mở với giá trị trường ``th_request_id`` (Yêu cầu) mặc định là ID của yêu cầu hỗ
  trợ hiện tại, người dùng điền các trường thông tin Thiết bị sửa chữa, Phân công cho
- Khi người dùng ấn Xác nhận, hệ thống sẽ kiểm tra quyền người dùng (phải là người được phân công hoặc có quyền quản lý),
  nếu không có quyền sẽ báo lỗi ``UserError``
- Hệ thống kiểm tra xem yêu cầu sửa chữa đã được tạo hay chưa, nếu rồi, báo lỗi ``UserError``
- Nếu chưa, tạo một yêu cầu sửa chữa (``th.fix.request``) mới với các trường thông tin liên quan và gắn nó với phiếu hỗ
  trợ (``helpdesk.ticket``)
- Cuối cùng, một thông báo sẽ được gửi để thông báo rằng yêu cầu sửa chữa đã được tạo

**2. Các hàm liên quan:**

- ``_compute_equipment_domain`` (th.maintenance.wizard)
- ``confirm_change`` (th.maintenance.wizard)

