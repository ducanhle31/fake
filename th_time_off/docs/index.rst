=================
I. Tổng quan
=================

A. Mô tả module
-----------------
Quản lý nghỉ phép cho nhân viên, phê duyệt, tính toán số phép

B. Đối tượng sử dụng
----------------------
* Nhân viên
* Hành chính nhân sự

C. Phụ thuộc (các module liên quan)
-------------------------------------
* Phụ thuộc vào các module: hr_holidays, th_base, th_employee

D. Chức năng chính
-------------------
Module Time Off (th_time_off) có các chức năng chính sau:

1. Quản lý loại nghỉ phép (hr_leave_type.py):

   - Cấu hình các loại nghỉ phép (nghỉ phép năm, nghỉ ốm, nghỉ không lương,...)
   - Cài đặt quy tắc tích lũy phép
   - Thiết lập quy trình phê duyệt cho từng loại

2. Quản lý đơn xin nghỉ phép (hr_leave.py):

   - Đăng ký nghỉ phép (cả ngày/nửa ngày/theo giờ)
   - Quy trình phê duyệt nhiều cấp
   - Tính toán số ngày nghỉ
   - Xử lý ngày làm bù
   - Kiểm tra trùng lặp thời gian nghỉ
   - Gửi email thông báo

3. Quản lý cấp phép (hr_leave_allocation.py):

   - Cấp số ngày phép cho nhân viên
   - Tính toán phép tích lũy theo kế hoạch
   - Theo dõi số ngày phép đã cấp/còn lại

4. Báo cáo nghỉ phép:

   - hr_leave_reports.py: Báo cáo tổng hợp tình hình nghỉ phép
   - th_leave_allocation_report.py: Báo cáo phân bổ ngày phép

5. Theo dõi chi tiết nghỉ phép (th_used_time_off.py):

   - Lưu chi tiết từng lần nghỉ phép
   - Thông tin về thời gian, loại nghỉ, nhân viên

E. Các quyền trong module
--------------------------
* Quyền người dùng
* Quyền quản lý
* Quyền trưởng phòng
* Quyền adminstrator
