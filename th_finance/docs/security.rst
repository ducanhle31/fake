==============
Phân quyền sử dụng
==============

Phân quyền trong module Finance:
============================
1. Phân quyền theo nhóm sổ nhật ký:

* Cho phép cấu hình nhân viên trong thiết lập Nhóm sổ nhật ký (Cấu hình).
* Nhân viên sẽ chỉ xem được các dữ liệu kế toán bao gồm Hóa đơn, Bút toán, Sổ thu chi, Sổ nhật ký,... có Sổ nhật ký thuộc Nhóm sổ nhật ký đã được cấu hình.

2. Quyền nhân viên kế toán AUM:

* Là nhóm quyền dành cho nhân viên Kế toán thanh toán và Kế toán đối soát.
* Cho phép nhân viên truy cập được vào đầy đủ tất cả tính năng trong module Kế toán ngoại trừ phần Cấu hình.
* Kế thừa nhóm quyền Xem đầy đủ tính năng Kế toán của base Odoo.
