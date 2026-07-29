Chi tiết chức năng
------------------


A.      Tạo hồ sơ
~~~~~~~~~~~~~~~~~~~~~~~~

Tạo hồ sơ trên cơ hội CRM, truy cập cơ hội CRM, trên giao diện chi tiết (form view) cơ hội, ấn nút tạo hồ sơ sẽ mở ra cửa sổ tạo mới hồ sơ sau đó ấn Lưu. Hồ sơ sau khi tạo thành công sẽ có nút smart button Hồ sơ để xem chi tiết hồ sơ của cơ hội đó.
Khi đã có hồ sơ, nút Tạo hồ sơ sẽ biến mất thay vào đó là nút Rút hồ sơ, khi nhấn nút Rút hồ sơ thì sẽ xóa đi hồ sơ của cơ hội.
*Các hàm liên quan: action_create_profile (tạo mới hồ sơ), action_open_profile (xem chi tiết hồ sơ), action_withdraw_profile (Rút hồ sơ)*

B.      Quản lý hồ sơ khách hàng.
~~~~~~~~~~~~~~~~~~~~~~~~

Truy cập Menu Hồ sơ – Quản lý hồ sơ - Trường học – Quản lý hồ sơ – Tất cả hồ sơ.
Mở ra danh sách(listview) chứa tất cả hồ sơ, nếu chọn theo Trường học trước khi mở ra danh sách hồ sơ, hồ sơ sẽ được lọc sẵn theo trường học đã chọn.
Chọn 1 bản ghi truy cập vào form view chi tiết của hồ sơ, thao tác chỉnh sửa dữ liệu hồ sơ,…

C.      Đợt bàn giao hồ sơ
~~~~~~~~~~~~~~~~~~~~~~~~

  	Truy cập Menu Hồ sơ – Đợt bàn giao hồ sơ.
  	Chức năng dùng để duyệt hồ sơ của khách hàng, tạo mới đợt bàn giao hồ sơ rồi dùng file xét duyệt bàn giao hồ sơ sau đó nhấn nút Duyệt hồ sơ tải lên, nếu không dùng file thì ấn nút Duyệt hồ sơ để lựa chọn thủ công các hồ sơ cần duyệt.Sau khi duyệt xong sẽ có nút Tải xuống hồ sơ duyệt.
  	*Các hàm liên quan: action_open_selected_profile (Chọn thủ công hồ sơ), action_take_upload_profile( Duyệt hồ sơ tải lên)*

E.     Cấu hình
~~~~~~~~~~~~~~~~~~~~~~~~

-          Tình trạng gọi hồ sơ: Quản lý tình trạng gọi của hồ sơ khách hàng
-          Thêm các điều kiện chuyển mối quan hệ tự động: Quản lý các điều kiện để chuyển level tự động cho cơ hội của CRM. Khi cơ hội thỏa mãn tất cả các điều kiện được setup, level (mối quan hệ) sẽ được tự động nhảy theo level đã cấu hình trong bảng.
            + Điều kiện nhảy level trong cấu hình:
                Chưa có hồ sơ:
                    Chưa có: Hồ sơ trên cơ hội chưa được tạo
                    Đã có: Hồ sơ đã được tạo
                Hồ sơ thiếu: Đã có hồ sơ và hồ sơ có tình trạng thiếu hoặc đủ tối thiểu
                Hồ sơ đủ: Đã có hồ sơ và hồ sơ có tình trạng đủ
                Đã bàn giao hồ sơ đủ: Cơ hội được đánh dấu chờ xét tuyển(th_check_admission)
                Quyểt định trúng tuyển: Cơ hội đã được đánh dấu trúng tuyển(th_admission_decision)
                Danh sách khai giảng: Cơ hội được đánh dấu có danh sách khai giảng(th_enrollment_list)
                Level: Các level sẽ tự động nhảy theo cấu hình level bên dưới

