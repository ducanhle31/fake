Chi tiết chức năng
------------------

A. Theo dõi Danh sách sinh viên
~~~~~~~~~~~~~~~~~~~~~~~~

**1. Luồng hoạt động:**

Đối tác xem hiển thị 3 phần Danh sách sinh viên theo trường, Danh sách toàn bộ sinh viên, Kho tiếp nhận
Đối tác cho xem tất cả thông tin của sinh viên bao gồm:
a)	Level, Mã khách hàng, Liên hệ cuối, Nhóm nguồn.
b)	Thông tin trường, ngành, lớp, người phụ trách, thông tin cá nhân sinh viên.
c)	Các tình trạng gọi, tình trạng học phí, Tình trạng sinh viên.
d)	Mô tả, thông tin liên hệ, kết quả học tập, Thông tin khác.
e)	Xem hồ sơ sinh viên.
f)	Đối tác có ghi chú

**2. Hàm liên quan:**

action_view_sale_order_b2b
action_view_student_profile_b2b
th_action_view_lead_srm_b2b

B. Theo dõi đơn hàng
~~~~~~~~~~~~~~~~~~~~~~~~

**1. Luồng hoạt động:**
Đối tác xem được danh sách đơn hàng của sinh viên thuộc sở hữu của đối tác, tổng tiền đơn hàng.
Xem chi tiết 1 đơn hàng, hóa đơn của sinh viên

**2. Hàm liên quan:**

_compute_payment_date
action_view_invoice_b2b
