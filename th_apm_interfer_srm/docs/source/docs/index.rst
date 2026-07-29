APM_INTERFER_SRM Module
=======================

I. Tổng quan
------------

1.1. Mô tả module
~~~~~~~~~~~~~~~~~
Module th_apm_interfer_srm là một module mở rộng trong hệ thống Odoo, được thiết kế để kết nối và đồng bộ hóa dữ liệu giữa quy trình quản lý cơ hội APM và hệ thống quản lý học viên (SRM). 
Module này tự động tạo hoặc cập nhật thông tin học viên trong SRM khi một hóa đơn liên quan đến cơ hội kinh doanh VSTEP được thanh toán.

1.2. Đối tượng sử dụng
~~~~~~~~~~~~~~~~~~~~~~
Module này được thiết kế cho các đối tượng người dùng sau:
1. Nhân viên APM (group_apm_user): Người tạo và quản lý cơ hội kinh doanh
2. Quản lý APM (group_apm_leader): Người giám sát quá trình chuyển đổi cơ hội thành học viên
3. Nhân viên SRM (group_srm_user): Người quản lý thông tin học viên sau khi được tạo từ APM
4. Quản lý SRM (group_srm_manager): Người giám sát dữ liệu học viên được đồng bộ từ APM
5. Quản trị viên hệ thống: Người cấu hình và theo dõi quá trình đồng bộ hóa dữ liệu

1.3. Phụ thuộc (các module liên quan)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Module này phụ thuộc vào các module sau:
- th_apm: Module quản lý cơ hội
- th_srm: Module quản lý học viên

1.4. Chức năng chính
~~~~~~~~~~~~~~~~~~~~
1. Tự động tạo học viên từ cơ hội:
   - Khi một hóa đơn xuất (out_invoice) liên quan đến cơ hội APM có nguồn gốc VSTEP được thanh toán
   - Hệ thống tự động tạo học viên trong SRM với thông tin lấy từ cơ hội APM
2. Đồng bộ thông tin học viên:
   - Chuyển đổi thông tin từ cơ hội APM sang hệ thống SRM
3. Quản lý sản phẩm và dịch vụ:
   - Đồng bộ sản phẩm/dịch vụ từ đơn hàng sang hồ sơ học viên
   - Cập nhật danh sách sản phẩm nếu học viên đã tồn tại trong hệ thống
4. Phòng tránh trùng lặp dữ liệu:
   - Kiểm tra sự tồn tại của học viên trong hệ thống SRM trước khi tạo mới
   - Cập nhật thông tin thay vì tạo mới nếu học viên đã tồn tại