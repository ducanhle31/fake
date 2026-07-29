II. Chi tiết chức năng và các hàm liên quan
=========================================
2.1. _compute_payment_state
Hàm ``_compute_payment_state()`` có chức năng chính là tạo sinh viên trong hệ thống SRM từ cơ hội kinh doanh trong APM khi hóa đơn được thanh toán đầy đủ.
Kiểm tra xem đa tồn tại sinh viên được tạo từ cơ hội APM này hay chưa, nếu chưa tồn tại thì tạo mới sinh viên, nếu đã tồn tại thì tạo mới sinh viên với thông tin từ cơ hội APM
nếu đã tồn tại cập nhật thông tin sản phẩm cho sinh viên








