.. ============================================================
.. TEMPLATE: srm_business.rst — Tài liệu Nghiệp vụ Module Quản lý Sinh viên (SRM)
.. Phiên bản: v1.1  24/04/2026
.. Người viết: KienTT
.. Người đọc: BA, DEV (đặc biệt dev mới), QA, PM (cần hiểu kỹ thuật để quản lý dự án hiệu quả)
.. Nguyên tắc: Mô tả "chuyện gì xảy ra" — KHÔNG mô tả "nhấn nút nào"
.. ============================================================

====================================================================
srm_business.rst — Tài liệu Nghiệp vụ Module Quản lý Sinh viên (SRM)
====================================================================

.. meta::
    :module: [th_srm]
    :cluster: [CS > ERP (Sambala)]
    :owner: [KienTT]
    :updated: [24/04/2026]

1. Tổng quan Nghiệp vụ
====================================================================

Hệ thống Quản lý sinh viên (SRM) là nền tảng cốt lõi để quản trị toàn bộ vòng đời sinh viên sau khi nhập học. Hệ thống thực hiện kết nối
dữ liệu tuyển sinh từ CRM để tiếp nhận sinh viên, cá nhân hóa kế hoạch học tập, điều phối các chiến dịch chăm sóc học phí/học tập, xử lý các yêu cầu từ cổng B2C
và cung cấp hệ thống báo cáo chuyển đổi đa chiều. SRM đóng vai trò then chốt trong việc đảm bảo trải nghiệm học tập liền mạch, tối ưu hóa năng suất của đội ngũ quản lý học tập và cung cấp dữ liệu phân tích để cải thiện hiệu quả hoạt động.

2. Đối tượng Sử dụng
====================================================================

.. list-table::
    :widths: 20 60 20
    :header-rows: 1

    *   - Vai trò
        - Công việc nghiệp vụ
        - Tần suất
    *   - Quản lý học tập (QLHT)
        - Tiếp nhận sinh viên, thực hiện các đợt chăm sóc học tập/học phí, lognote tương tác, theo dõi kết quả học tập
        - Hàng ngày
    *   - Trưởng nhóm/Quản lý
        - Chia cơ hội cho nhân sự, phê duyệt các đợt chăm sóc, kiểm tra năng suất tương tác và báo cáo tổng hợp
        - Hàng ngày
    *   - Kế toán
        - Ghi nhận thanh toán hóa đơn để hệ thống tự động hoàn thành phiếu chăm sóc học phí
        - Định kỳ
    *   - Quản trị viên (Admin)
        - Cấu hình tham số hệ thống (Môn học, điều kiện thực tập, trạng thái học phí...)
        - Khi có thay đổi

3. Luồng Nghiệp vụ Chính
====================================================================

3.1 Luồng 3A — Tiếp nhận Sinh viên từ CRM ``[COS-SAM-SRM-006]``
--------------------------------------------------------------------

**Mục đích:** Chuyển đổi dữ liệu từ giai đoạn tuyển sinh sang giai đoạn quản lý đào tạo thông qua kho tiếp nhận SRM.

**Các bước:**

.. list-table::
    :widths: 5 25 70
    :header-rows: 1

    *   - Bước
        - Mô tả
        - Tham chiếu
    *   - 1
        - Tự động chuyển dữ liệu Cơ hội L8
        - Khi CRM xác nhận "Cơ hội L8" (trạng thái đã đóng học phí ban đầu), hệ thống tự động đẩy dữ liệu hồ sơ (Trường, Ngành, Khóa, Mã cơ hội CRM) sang kho tiếp nhận SRM thông qua tích hợp API/bảng trung gian. Dữ liệu tự động tạo sinh viên mới với mã cơ hội CRM.
    *   - 2
        - Chia sinh viên cho đội/cá nhân
        - Trưởng nhóm thực hiện chia sinh viên từ kho tiếp nhận cho từng đội nhóm hoặc cá nhân phụ trách
    *   - 3
        - Xác nhận và bắt đầu quản lý
        - Sau khi được phân công, hồ sơ sinh viên chính thức đi vào quy trình quản lý học tập và học phí. QLHT có thể bắt đầu tạo các đợt chăm sóc.

3.2 Luồng 3B — Chăm sóc Học phí & Đơn hàng ``[COS-SAM-SRM-004, 005, 009, 010]``
--------------------------------------------------------------------

**Mục đích:** Quản lý thu hồi học phí theo từng đợt thông qua phiếu chăm sóc tự động.

**Các bước:**

.. list-table::
    :widths: 5 25 70
    :header-rows: 1

    *   - Bước
        - Mô tả
        - Tham chiếu
    *   - 1
        - Tạo đợt chăm sóc
        - Người phụ trách chọn nhóm SV và import file học phí để tạo đợt chăm sóc học phí tập trung. Đợt có thể chia theo đội nhóm hoặc cá nhân.
    *   - 2
        - Tạo Đơn hàng/Hóa đơn
        - Hệ thống tự động tạo các phiếu chăm sóc kèm Đơn hàng (Sale Order) và Hóa đơn (Invoice) nối tới từng SV. Đơn hàng được tạo bằng background job, chunk 100 phiếu mỗi lần gọi.
    *   - 3
        - Xử lý phiếu
        - QLHT gọi điện, lognote trạng thái (Hẹn nộp, nộp đủ, bảo lưu...). Trạng thái học phí tự động restart khi sang đợt mới.
    *   - 4
        - Cập nhật số tiền / số lượng từ phiếu
        - Khi thay đổi số lượng tín chỉ hoặc số tiền trên phiếu chăm sóc học phí, hệ thống tự động cập nhật lại số lượng và số tiền trên dòng đơn hàng (Sale Order) và dòng hóa đơn (Invoice) liên kết. Nếu thay đổi kỳ học → đồng bộ kỳ học lên SO và Invoice. Nếu hóa đơn chưa thanh toán, người dùng được phép chỉnh sửa số lượng và số tiền trên phiếu; nếu đã thanh toán, các trường này bị khóa (readonly).

**Ghi chú về quyền chỉnh sửa:**

- SRM User không phải người chăm sóc phiếu: toàn bộ trường trên phiếu bị khóa quyền chỉnh sửa (readonly), bao gồm số lượng tín chỉ và số tiền.
- Trưởng nhóm (Manager) và Quản trị viên (Admin): được phép chỉnh sửa mọi trường trên phiếu.
- Wizard "Cập Nhật Số Lượng" cho phép cập nhật hàng loạt số lượng tín chỉ trên nhiều phiếu cùng lúc, áp dụng cùng quyền kiểm tra.
- Wizard "Cập Nhật Trạng Thái Học Phí" cho phép cập nhật hàng loạt trạng thái học phí và trạng thái học phí cụ thể.

3.3 Luồng 3C — Quản lý Chăm sóc học tập ``[COS-SAM-SRM-007, 008]``
--------------------------------------------------------------------

**Mục đích:** Nhắc nhở lịch login, hạn làm bài tập và lịch thi nhằm đảm bảo tiến độ học tập.

**Các bước:**

.. list-table::
    :widths: 5 25 70
    :header-rows: 1

    *   - Bước
        - Mô tả
        - Tham chiếu
    *   - 1
        - Tạo đợt học tập
        - Thiết lập chiến dịch chăm sóc dựa trên các mốc thời gian (hạn kiểm tra, lịch thi)
    *   - 2
        - Giao phiếu chăm sóc
        - Hệ thống tự động chia phiếu cho nhân sự phụ trách nhóm sinh viên tương ứng. Nếu chế độ chia theo đội nhóm, sử dụng cơ chế round-robin: mỗi phiếu mới được gán cho thành viên kế tiếp trong danh sách đội nhóm theo thứ tự vòng tròn, đảm bảo công việc được chia đều cho các thành viên.
    *   - 3
        - Theo dõi tiến độ
        - QLHT ghi nhận trạng thái liên hệ và cập nhật kết quả học tập tạm thời vào phiếu.
    *   - 4
        - Cập nhật tình trạng CC VSTEP
        - Trên phiếu học tập của sinh viên VSTEP, QLHT cập nhật trạng thái CC (Đã có CC / Quan tâm Vstep / Chưa có CC). Trường này chỉ hiển thị khi sinh viên thuộc chương trình VSTEP. SRM User chỉ được phép sửa trường này khi là người chăm sóc phiếu; Trưởng nhóm và Admin không bị giới hạn.
    *   - 5
        - Đồng bộ trạng thái VSTEP
        - Khi thay đổi tình trạng sinh viên trên phiếu (Tình trạng sinh viên Vstep → Đang Học / Ngưng Học / Kết thúc khóa học), hệ thống tự động đồng bộ ngược lên hồ sơ sinh viên. Nếu chọn "Ngưng Học", trường "Ngày Ngưng Học" tự động được set. Trường tình trạng chi tiết hiển thị theo từng nhánh: "Đang Học" → Bình thường / Nguy cơ; "Ngưng Học" → Do Học Viên / Do Hệ Thống / Do Hỗ trợ; "Kết thúc khóa học" → Hoàn thành / Chưa hoàn thành.

**Ghi chú về phân quyền trên phiếu học tập:**

- Tình trạng CC Vstep: SRM User chỉ được sửa khi là người chăm sóc phiếu hiện tại. Trưởng nhóm và Admin: được sửa mọi trường.
- Trạng thái phiếu học tập: domain động theo loại phiếu (Loại phiếu học tập).
- Tình trạng gọi: tự động cập nhật liên hệ lần cuối khi thay đổi.

3.4 Luồng 3D — Kiểm tra Năng suất & Điều kiện thi ``[COS-SAM-SRM-011, 012]``
--------------------------------------------------------------------

**Mục đích:** Giám sát năng suất làm việc hàng ngày của nhân sự vận hành và Kiểm tra điều kiện thi của sinh viên.

**Các bước:**

.. list-table::
    :widths: 5 25 70
    :header-rows: 1

    *   - Bước
        - Mô tả
        - Tham chiếu
    *   - 1
        - Kiểm tra tương tác
        - Trưởng nhóm xem tổng lượt tương tác (lognote) của nhân viên/đội nhóm từ ngày đến ngày
    *   - 2
        - Truy vết năng suất
        - Bảng nội dung tương tác cho phép lọc theo từ khóa (KNM, Hẹn nộp) và link trực tiếp đến phiếu chăm sóc tương ứng
    *   - 3
        - Kiểm tra điều kiện thi
        - Lọc danh sách SV theo môn học và trạng thái (Đạt/Không đạt) dựa trên điểm thành phần đã import

3.5 Tích hợp Cổng B2C (SRM ↔ Cổng B2C)
--------------------------------------------------------------------

**Mục đích:** Đồng bộ dữ liệu học phí giữa hệ thống SRM và Cổng B2C (cổng thanh toán dành cho sinh viên). Nhờ đó, sinh viên có thể xem thông tin học phí, trạng thái thanh toán và các môn học trên Cổng B2C.

**3.5.1 Chiều dữ liệu**

.. list-table::
    :widths: 25 75
    :header-rows: 1

    *   - Hướng
        - Mô tả nghiệp vụ
    *   - **SRM → Cổng B2C** (đẩy dữ liệu học phí)
        - Khi phiếu học phí được tạo hoặc có thay đổi, hệ thống tự động đẩy thông tin sang Cổng B2C để sinh viên có thể tra cứu.
    *   - **Cổng B2C → SRM** (truy vấn thông tin)
        - Cổng B2C gọi về SRM để lấy thông tin sinh viên (tên, số điện thoại, trạng thái học phí...) phục vụ hiển thị cho sinh viên.
    *   - **Không có cập nhật thanh toán từ B2C**
        - Trạng thái thanh toán học phí do Kế toán xác nhận trực tiếp trên hệ thống SRM. Cổng B2C chỉ hiển thị, không có quyền cập nhật trạng thái thanh toán.

**3.5.2 Đồng bộ từ SRM sang Cổng B2C**

Khi nào dữ liệu được đẩy sang Cổng B2C:

.. list-table::
    :widths: 30 70
    :header-rows: 1

    *   - Sự kiện
        - Hành động hệ thống
    *   - Nhân viên nhấn "Đồng bộ B2C" trên một phiếu học phí
        - Phiếu học phí được gửi sang Cổng B2C
    *   - Nhân viên nhấn "Đồng bộ B2C" trên một đợt học phí
        - Toàn bộ phiếu trong đợt được gửi sang Cổng B2C cùng lúc
    *   - Thay đổi thông tin trên phiếu đã đồng bộ
        - Phiếu được tự động cập nhật lại trên Cổng B2C. Các trường trigger bao gồm: mã sinh viên, lớp, trường, số lượng tín chỉ, số tiền, kỳ học, môn học, trạng thái học phí, mã QR thanh toán.
    *   - Xóa phiếu học phí đã đồng bộ
        - Phiếu được tự động xóa khỏi Cổng B2C
    *   - Thay đổi thông tin sinh viên (mã SV, lớp, trường)
        - Tất cả phiếu học phí đã đồng bộ của sinh viên đó được cập nhật lại trên Cổng B2C

Thông tin được đồng bộ sang Cổng B2C:

.. list-table::
    :widths: 35 65
    :header-rows: 1

    *   - Thông tin
        - Giải thích
    *   - Mã phiếu học phí
        - VD: SRM.HP00123 — mã duy nhất của phiếu trên hệ thống
    *   - Mã sinh viên, Lớp, Trường
        - Thông tin định danh sinh viên
    *   - Trạng thái học phí
        - Chưa hoàn thành / Hoàn thành
    *   - Tổng số tín chỉ, Đơn giá, Thành tiền
        - Số tín chỉ × đơn giá = tổng học phí
    *   - Ngày bắt đầu / kết thúc đợt học phí
        - Thời hạn nộp học phí
    *   - Danh sách môn học
        - Các môn học trong kỳ: tên môn, mã môn, số tín chỉ
    *   - Mã QR thanh toán
        - Mã QR cho sinh viên quét thanh toán qua Cổng B2C

**3.5.3 Cổng B2C truy vấn thông tin từ SRM**

Cổng B2C có thể gọi về SRM để lấy thông tin phục vụ hiển thị cho sinh viên:

.. list-table::
    :widths: 30 70
    :header-rows: 1

    *   - Mục đích
        - Chi tiết
    *   - Tra cứu thông tin một sinh viên
        - Bằng mã sinh viên hoặc mã CRM: trả về tên, số điện thoại, email, ngày sinh, mã SV, trạng thái học phí, giới tính, nơi sinh, ngành, lớp, ngày nhập học.
    *   - Tra cứu hàng loạt
        - Tìm kiếm thông tin nhiều sinh viên cùng lúc (tối đa 100 mã), phục vụ hiển thị danh sách trên Cổng B2C.

**3.5.4 Cổng B2C thao tác với phiếu học phí trên SRM**

Ngoài truy vấn, Cổng B2C có thể tạo mới, cập nhật hoặc xóa phiếu học phí trên SRM:

.. list-table::
    :widths: 30 70
    :header-rows: 1

    *   - Thao tác
        - Mô tả
    *   - Cập nhật trạng thái phiếu
        - Cổng B2C có thể cập nhật trạng thái học phí trên phiếu (không phải trạng thái thanh toán — thanh toán do Kế toán xử lý trên hệ thống SRM).
    *   - Tạo mới phiếu học phí
        - Cổng B2C gửi yêu cầu tạo phiếu mới lên SRM. Hệ thống tự động tìm sinh viên theo mã sinh viên và tạo phiếu kèm danh sách môn học. Nếu mã phiếu đã tồn tại, hệ thống báo lỗi trùng.
    *   - Cập nhật nhiều phiếu cùng lúc
        - Cổng B2C gửi danh sách phiếu cần cập nhật. Hệ thống cập nhật thông tin phiếu và danh sách môn học (xóa môn cũ, thêm môn mới).
    *   - Xóa phiếu học phí
        - Cổng B2C gửi yêu cầu xóa phiếu. Hệ thống xóa phiếu cùng các môn học liên quan.

3.6 Tích hợp ZNS (Zalo Notification Service)
--------------------------------------------------------------------

**Mục đích:** Gửi tin nhắn thông báo qua Zalo OA (ZNS) đến sinh viên để nhắc nhở về lịch học, lịch thi, học phí hoặc thông báo mở môn học mới.

**3.6.1 Các loại chiến dịch ZNS**

.. list-table::
    :widths: 20 80
    :header-rows: 1

    *   - Loại chiến dịch
        - Mục đích
    *   - Lịch học
        - Nhắc nhở sinh viên về lịch học, mốc thời gian quan trọng
    *   - Lịch thi
        - Nhắc lịch thi, hạn nộp bài kiểm tra
    *   - Học phí
        - Nhắc nhở đóng học phí kèm thông tin thanh toán. Danh sách người nhận được chọn từ các phiếu học phí đã đồng bộ lên Cổng B2C.
    *   - Mở môn
        - Thông báo khi có môn học mới được khai giảng

**3.6.2 Luồng gửi ZNS từ SRM**

.. list-table::
    :widths: 10 90
    :header-rows: 1

    *   - Bước
        - Mô tả
    *   - 1
        - Nhân viên tạo chiến dịch ZNS: nhập tên chiến dịch, chọn loại (lịch học / lịch thi / học phí / mở môn), chọn mẫu tin đã được Zalo duyệt, và chọn danh sách sinh viên nhận tin. Nếu là chiến dịch học phí, hệ thống cho phép chọn từ các phiếu học phí đã đồng bộ lên Cổng B2C. Để tránh spam, hệ thống chỉ hiển thị sinh viên chưa nhận tin nhắn từ chiến dịch này trước đó.
    *   - 2
        - Nhân viên gửi duyệt chiến dịch. Hệ thống tự động thông báo cho Trưởng nhóm.
    *   - 3
        - Trưởng nhóm / Quản trị viên xem xét và phê duyệt. Hệ thống kiểm tra chi phí ước tính của chiến dịch so với số dư ví nhóm và giới hạn số tin nhắn được gửi trong ngày. Nếu đủ điều kiện → phê duyệt. Chiến dịch chuyển sang trạng thái "Đang triển khai" và hệ thống tạm ứng chi phí từ ví nhóm và ví Zalo-Sam.
    *   - 4
        - BE-Zalo nhận chiến dịch và gửi tin nhắn qua hệ thống ZCA của Zalo. Trạng thái tin nhắn: Đang gửi / Thành công / Lỗi.
    *   - 5
        - BE-Zalo đồng bộ kết quả gửi về SRM. Kết quả được cập nhật trên từng phiếu học phí của sinh viên: gửi thành công, đã tiếp nhận, hoặc gửi thất bại kèm lý do để nhân viên xử lý và gửi lại.
    *   - 6
        - Chiến dịch kết thúc: hệ thống cập nhật chi phí thực tế và hoàn trả phần dư (nếu có) vào ví nhóm và ví Zalo-Sam.

**3.6.3 Trường ZNS trên phiếu học phí SRM**

Mỗi phiếu học phí có thể được gắn với một chiến dịch ZNS và hiển thị trạng thái gửi tin:

.. list-table::
    :widths: 30 70
    :header-rows: 1

    *   - Trường
        - Giải thích
    *   - Chiến dịch ZNS
        - Chiến dịch ZNS đã gửi tin cho phiếu này
    *   - Trạng thái gửi ZNS
        - "Gửi thành công" / "Server ZCA đã tiếp nhận" / "Gửi thất bại"
    *   - Thời gian gửi tin
        - Thời điểm tin nhắn được gửi đi
    *   - Thời gian nhận tin
        - Thời điểm sinh viên nhận được tin nhắn Zalo

**3.6.4 Quy trình duyệt mẫu tin ZNS**

Trước khi sử dụng, mẫu tin ZNS phải trải qua quy trình phê duyệt:

.. list-table::
    :widths: 25 75
    :header-rows: 1

    *   - Trạng thái
        - Mô tả
    *   - Nháp
        - Nhân viên tạo mới hoặc chỉnh sửa mẫu tin. Có thể xem trước giao diện tin nhắn.
    *   - Chờ duyệt nội bộ
        - Nhân viên gửi mẫu tin lên để Trưởng nhóm / Quản trị viên xem xét.
    *   - Từ chối nội bộ
        - Trưởng nhóm / Quản trị viên từ chối kèm lý do. Nhân viên có thể chỉnh sửa và gửi duyệt lại.
    *   - Chờ kích hoạt OA
        - Tất cả người duyệt nội bộ đã phê duyệt. Mẫu tin được gửi lên Zalo để Zalo xem xét.
    *   - OA từ chối
        - Zalo từ chối mẫu tin kèm lý do. Nhân viên chỉnh sửa và gửi duyệt lại Zalo.
    *   - Đã kích hoạt
        - Mẫu tin đã được Zalo chấp thuận và có thể sử dụng cho chiến dịch. Quản trị viên có thể hủy kích hoạt nếu cần.


4. Quy tắc Nghiệp vụ (Business Rules)
====================================================================

.. list-table::
    :widths: 15 60 25
    :header-rows: 1

    *   - Mã
        - Quy tắc
        - Áp dụng khi
    *   - BR-SRM-01
        - Khi thay đổi trạng thái sinh viên sang "Ngưng học", hệ thống phải tự động điền "Ngày ngưng học" bằng ngày hiện tại
        - Cập nhật trạng thái sinh viên
    *   - BR-SRM-02
        - Mọi thay đổi lognote hoặc trạng thái gọi đều phải tự động cập nhật lại "Ngày liên hệ cuối" trên hồ sơ sinh viên
        - Tương tác với sinh viên
    *   - BR-SRM-03
        - Phiếu chăm sóc học phí chỉ được chuyển trạng thái "Hoàn thành" khi Kế toán xác nhận thanh toán trên hóa đơn tương ứng
        - Thu học phí
    *   - BR-SRM-04
        - Khi Người dùng là người phụ trách sinh viên nhưng KHÔNG phải người được gán chăm sóc phiếu, thì toàn bộ trường trên phiếu chăm sóc học phí bị khóa quyền chỉnh sửa (readonly). Trưởng nhóm và Admin không bị giới hạn này.
        - Phân công chăm sóc phiếu
    *   - BR-SRM-05
        - Khi thay đổi số lượng tín chỉ hoặc số tiền trên phiếu chăm sóc học phí, hệ thống tự động cập nhật lại số lượng và số tiền trên dòng đơn hàng (Sale Order) và dòng hóa đơn (Invoice) liên kết. Các trường này chỉ được sửa khi hóa đơn chưa thanh toán. SRM User không phải người chăm sóc phiếu không được phép sửa các trường này.
        - Cập nhật số tiền từ phiếu học phí
    *   - BR-SRM-06
        - Trên phiếu học tập của sinh viên VSTEP, trường "Tình trạng CC" chỉ được phép sửa bởi người là người chăm sóc phiếu hiện tại. Trưởng nhóm và Admin: toàn quyền sửa.
        - Cập nhật tình trạng CC VSTEP
    *   - BR-SRM-07
        - Khi xóa hóa đơn SRM mà phiếu học phí đã đồng bộ Cổng B2C, hệ thống tự động reset mã hóa đơn trên phiếu và cập nhật lại Cổng B2C (chỉ mất mã QR thanh toán ở Cổng B2C)
        - Xóa hóa đơn SRM
    *   - BR-SRM-08
        - Khi thông tin sinh viên thay đổi (mã SV, lớp hoặc trường), hệ thống tự động tìm tất cả phiếu đã đồng bộ Cổng B2C của sinh viên đó và cập nhật lại trên Cổng B2C
        - Thay đổi thông tin sinh viên

5. Liên kết Nghiệp vụ với Module Khác
====================================================================

.. list-table::
    :widths: 20 20 70
    :header-rows: 1

    *   - Module
        - Hướng
        - Mô tả nghiệp vụ
    *   - CRM
        - CRM → SRM (tự động)
        - Khi cơ hội chuyển sang trạng thái L8 (đã đóng học phí ban đầu), dữ liệu tự động được tạo thành sinh viên mới trong kho tiếp nhận SRM, kèm mã cơ hội CRM để truy vết nguồn.
    *   - Sale Order / Account
        - SRM → Sale / Account
        - Tự động tạo đơn hàng (chunk 100) và hóa đơn khi tạo phiếu chăm sóc học phí; trạng thái thanh toán hóa đơn tự động cập nhật trạng thái học phí trên phiếu và sinh viên. Hoàn tiền qua wizard tạo hóa đơn đảo ngược.
    *   - Đội nhóm SRM
        - SRM → SRM
        - Cơ chế phân công round-robin: mỗi phiếu mới được gán cho thành viên kế tiếp trong danh sách đội nhóm, đảm bảo công việc chia đều. Hệ thống tự động tăng vòng sau mỗi lần gán.
    *   - Cổng B2C
        - SRM → Cổng B2C / Cổng B2C → SRM
        - SRM đẩy dữ liệu phiếu học phí/hóa đơn sang Cổng B2C. Cổng B2C gọi API query thông tin sinh viên về SRM và thao tác với phiếu học phí.
    *   - ZNS (Zalo OA)
        - SRM → ZNS / ZNS → SRM
        - Khi loại chiến dịch là "Học phí", danh sách người nhận được chọn từ phiếu học phí đã đồng bộ Cổng B2C. Kết quả gửi ZNS được đồng bộ ngược về Odoo và cập nhật trạng thái trên phiếu SRM.

6. Thuật ngữ Nghiệp vụ
====================================================================

.. list-table::
    :widths: 30 70
    :header-rows: 1

    *   - Thuật ngữ
        - Giải thích
    *   - Cơ hội L8
        - Trạng thái dữ liệu khách hàng đã đóng học phí ban đầu, sẵn sàng chuyển sang quản lý đào tạo
    *   - Phiếu chăm sóc (CTS)
        - Bản ghi dùng để theo dõi quá trình tương tác giữa QLHT và SV cho một mục tiêu cụ thể (Học tập/Học phí)
    *   - Lognote
        - Nhật ký lưu vết mọi thao tác và nội dung tương tác trên hệ thống để phục vụ kiểm tra năng suất
    *   - Level (0-8)
        - Các cấp độ tương ứng với tiến trình học tập của sinh viên từ khi nhập học đến khi hoàn thành
    *   - Round-robin
        - Cơ chế chia đều công việc theo vòng tròn: mỗi phiếu mới được gán cho thành viên kế tiếp trong danh sách đội nhóm, đảm bảo công việc chia đều cho các thành viên
    *   - Đã đồng bộ Cổng B2C
        - Trường đánh dấu trên phiếu học phí cho biết phiếu đã được đẩy sang Cổng B2C. Chỉ phiếu đã đồng bộ mới trigger cập nhật tự động khi thay đổi thông tin.

7. Lịch sử Thay đổi Nghiệp vụ
====================================================================

.. list-table::
    :widths: 15 55 30
    :header-rows: 1

    *   - Thời gian
        - Thay đổi
        - Tham chiếu
    *  	- 25/11/2024
        - Bàn giao hệ thống SRM Phase 1: Các chức năng kho tiếp nhận, danh sách SV và chăm sóc
        - Biên bản bàn giao
    *  	- 06/12/2024
        - Vận hành module quản lý đợt chăm sóc và đơn hàng tự động
        - Biên bản bàn giao
