Chi tiết chức năng
------------------

A. Tạo mẫu ZNS
~~~~~~~~~~~~~~~~~~~~~~~~

**1. Luồng hoạt động:**

- Tại menu **Mẫu tin ZNS** trên hệ thống Sambala-Zalo:
  - Người dùng có thể **tạo mới mẫu tin**, nhập thông tin:
    - Tên mẫu tin
    - Loại mẫu tin (tùy chỉnh / xác thực / thanh toán / voucher / đánh giá dịch vụ)
    - Loại nội dung (Giao dịch / Chăm sóc KH / Khuyến mãi)
    - Bố cục, dữ liệu mẫu (params), ID_OA
  - Có thể **xem trước giao diện mẫu tin** khi khởi tạo hoặc chỉnh sửa.

- Sau khi tạo hoặc chỉnh sửa, người dùng (nhân viên) nhấn **Gửi duyệt**:
  - Mẫu tin chuyển trạng thái **Chờ duyệt nội bộ**.
  - Trưởng nhóm / Quản trị viên **duyệt hoặc từ chối**.
    - Nếu bị từ chối → hiển thị lý do, người dùng có thể chỉnh sửa và gửi duyệt lại.
    - Nếu được duyệt → mẫu tin chuyển sang trạng thái **Chờ kích hoạt** và được gửi lên BE-Zalo → ZCA.

- Trên ZCA:
  - Nếu bị từ chối → trả về trạng thái **Không được duyệt**, kèm lý do.
  - Nếu được duyệt → trạng thái chuyển thành **Đã kích hoạt (ENABLE)**, lưu kèm đơn giá mẫu tin.

- Người dùng có thể:
  - **Tìm kiếm, lọc, nhóm theo** tên mẫu, trạng thái, người tạo.
  - **Tái sử dụng mẫu tin** đã kích hoạt cho các chiến dịch khác.
  - Quản trị viên có thể **hủy kích hoạt** mẫu tin (nếu không bị chiến dịch sử dụng) và **tái kích hoạt** khi cần.

- Hệ thống ghi nhận **lịch sử chỉnh sửa và thay đổi trạng thái** (người thực hiện, thời gian).

**2. Các hàm liên quan:**

- ``create`` (th.zns.template)
- ``write`` (th.zns.template)
- ``_compute_template_price`` (th.zns.template)
- ``_compute_is_outside_working_hours`` (th.zns.template)
- ``action_internal_waiting`` (th.zns.template)

B. Quản lý chiến dịch gửi tin ZNS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**1. Luồng hoạt động:**

Tại menu Chiến dịch ZNS trên hệ thống Sambala-Zalo:

 - Người dùng (nhân viên) có thể tạo mới chiến dịch, nhập:

    - Tên chiến dịch

    - Loại chiến dịch (Lịch học / Lịch thi / Học phí / Lịch mở môn)

    - Thời gian gửi

    - Chọn mẫu tin ZNS (chỉ được chọn mẫu đã kích hoạt)

    - Chọn danh sách người nhận (từ phiếu SRM; chỉ chọn sinh viên chưa nhận tin trước đó để tránh spam)

Sau khi tạo xong, nhấn Gửi duyệt:

 - Chiến dịch chuyển trạng thái Chờ duyệt.

 - Trưởng nhóm / Quản trị viên phê duyệt:

    - Hệ thống kiểm tra chi phí tạm tính so với số dư ví nhóm và giới hạn số lượng tin gửi trong ngày.

    - Nếu không đủ điều kiện → từ chối duyệt, trả về lý do.

    - Nếu đủ → phê duyệt → chiến dịch chuyển sang trạng thái Đang triển khai.

    - Hệ thống tự động tạm ứng chi phí từ ví nhóm và ví Zalo-Sam.

Gửi tin và đồng bộ kết quả:

 - BE-Zalo tiếp nhận chiến dịch và gửi tin qua ZCA.

 - Trạng thái tin nhắn: PENDING / SUCCESS / ERROR.

 - BE-Zalo đồng bộ kết quả gửi về Sambala-Zalo định kỳ (hoặc người dùng đồng bộ thủ công).

 - SRM cập nhật trạng thái gửi tin trên từng phiếu của sinh viên:

    - Thành công → gắn kết quả “Thành công”

    - Thất bại → gắn “Thất bại” kèm lý do lỗi để xử lý và gửi lại

Hoàn tất chiến dịch:

 - Khi kết thúc chiến dịch, hệ thống tự động cập nhật chi phí thực tế, hoàn trả phần dư (nếu có) vào ví nhóm và ví Zalo-Sam.

Người dùng có thể xem:

 - Danh sách chiến dịch (nháp / chờ duyệt / từ chối / triển khai / hoàn thành)

 - Chi tiết chiến dịch: tên người nhận, số điện thoại, trạng thái, thời gian gửi và nhận, lý do lỗi.
**2. Các hàm liên quan:**

- ``_compute_th_team_id``

C. Quản lý chi phí
~~~~~~~~~~~~~~~~~~~~~

**1. Luồng hoạt động:**

- Trưởng nhóm tạo **phiếu xin duyệt chi phí** trên Sambala-Zalo:
  - Nhập số tiền xin cấp và lý do
  - Gửi duyệt cho Kế toán

- Kế toán phê duyệt:
  - Nạp tiền vào ZCA qua tài khoản Tài chính viên
  - Xác nhận phiếu đã nạp thành công, kèm số tiền thực tế
  - Hệ thống tự động cập nhật số tiền vào ví nhóm và ví Zalo-Sam

- Khi chiến dịch được phê duyệt:
  - Hệ thống tự động **khấu trừ chi phí tạm ứng**
  - Khi chiến dịch kết thúc, cập nhật lại chi phí thực tế và hoàn trả phần dư
**2. Các hàm liên quan:**

- ``create`` (th.wallet.transaction)

D. Quản lý dữ liệu và đồng bộ
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- BE-Zalo chịu trách nhiệm kết nối với ZCA qua API:
  - Đồng bộ mẫu tin ZNS từ ZCA về Sambala-Zalo
  - Nhận yêu cầu tạo mẫu tin và gửi lên ZCA
  - Gửi tin chiến dịch từ Sambala-Zalo lên ZCA
  - Đồng bộ trạng thái tin nhắn và dữ liệu liên quan (loại nội dung, giới hạn tin mỗi ngày)

- Sambala-Zalo nhận kết quả và cập nhật lại cho người dùng


.. |icon_download| image:: ../_static/images/download.png
   :width: 20px
   :height: 20px
   :align: middle
