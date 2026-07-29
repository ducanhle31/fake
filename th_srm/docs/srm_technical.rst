.. =====================================================================================================
.. TEMPLATE: srm_technical.rst — Tài liệu Kỹ thuật Module Quản lý Quan hệ Sinh viên (SRM)
.. Phiên bản: v1.1  24/04/2026
.. Người viết: KienTT
.. Người đọc: BA, DEV (đặc biệt dev mới), QA, PM (cần hiểu kỹ thuật để quản lý dự án hiệu quả)
.. Nguyên tắc: Mô tả "hệ thống được xây dựng thế nào"
.. =====================================================================================================

====================================================================
V1: srm_technical.rst — Tài liệu Kỹ thuật Module Quản lý Quan hệ Sinh viên (SRM)
====================================================================
.. meta::
  :module: [th_srm]
  :cluster: [CS > ERP (Sambala)]
  :owner: [KienTT]
  :updated: [24/04/2026]

1. Thông tin Module
====================================================================

.. list-table::
  :widths: 30 70
  :header-rows: 1

  *   - Thông tin
      - Giá trị
  *   - Tên kỹ thuật
      - ``th_srm``
  *   - Module Odoo gốc kế thừa
      - ``base`` (res.partner, res.users), ``sale_management`` (sale.order), ``account`` (account.move, account.payment), ``mail`` (mail.message)
  *   - Module nội bộ Sambala phụ thuộc
      - ``th_setup_parameters`` (th.origin, th.status.category, th.status.detail, th.major),
        ``th_contact`` (res.partner SRM fields),
        ``th_select_module`` (sản phẩm hoàn tiền),
        ``form_readonly`` (cơ chế readonly_domain),
        ``th_queue_job`` (background job với with_delay)
  *   - Repository
      - ``https://github.com/aumcntt/sambala/tree/master/th_srm``
  *   - Cụm hệ sinh thái
      - Sambala SRM
  *   - Version module
      - 16.0.07032026

2. Data Model
====================================================================

2.1. th.student (Hồ sơ Sinh viên) — *Model chính SRM*
--------------------------------------------------------------------

**Mục đích**: Lưu trữ thông tin chi tiết từng sinh viên, xuyên suốt các giai đoạn: Đang học, Ngưng học, Bảo lưu, Tốt nghiệp; theo dõi trạng thái học phí, học tập, kết quả thi; và quản lý phân công chăm sóc tạm thời/cố định giữa nhân sự SRM.

**Field quan trọng (custom):**

.. list-table::
  :widths: 30 20 50
  :header-rows: 1

  * - Field
    - Kiểu
    - Mô tả
  * - ``th_partner_id``
    - Many2one
    - Liên kết sang đối tác ``res.partner`` (bản ghi khách hàng/sinh viên gốc)
  * - ``th_student_code``
    - Char
    - Mã sinh viên của Trường (required), dùng để định danh duy nhất sinh viên, kiểm tra trùng lặp khi create.
  * - ``th_code``
    - Char
    - Mã khách hàng AUM, liên kết từ ``th_partner_id.th_customer_code``
  * - ``th_origin_id``
    - Many2one
    - Liên kết sang ``th.origin`` — Trường học (VSTEP / TNU / AOF...)
  * - ``th_major_id``
    - Many2one
    - Liên kết sang ``th.major`` — Ngành học, domain động theo ``th_origin_id``
  * - ``th_semester``
    - Selection
    - Kỳ học hiện tại (L0–L9). Thay đổi trigger reset trạng thái tình trạng gọi, học phí, nơi đóng học phí.
  * - ``th_class``
    - Char
    - Khóa sinh viên
  * - ``th_specialization_class``
    - Char
    - Lớp chuyên ngành
  * - ``th_status``
    - Selection
    - Tình trạng sinh viên chung: Đang Học / Ngưng Học / Tốt Nghiệp / Bảo Lưu / Đóng trạm / Kết Thúc Khóa Học
  * - ``th_student_status_particular``
    - Many2one
    - Tình trạng chi tiết sinh viên, domain động theo ``th_status``. Khi thay đổi sẽ đồng bộ ngược lên ``th.student``.
  * - ``th_status_vstep``
    - Selection
    - Tình trạng VSTEP: Đang Học / Ngưng Học / Kết thúc khóa học. Chỉ hiển thị khi ``is_vstep = True``.
  * - ``th_on_learning_vstep``
    - Selection
    - Tình trạng Đang Học chi tiết VSTEP: Bình thường / Nguy cơ
  * - ``th_stop_learning_vstep``
    - Selection
    - Tình trạng Ngưng Học chi tiết VSTEP: Do Học Viên / Do Hệ Thống / Do Hỗ trợ
  * - ``th_completed_learning_vstep``
    - Selection
    - Tình trạng Kết thúc Khóa học VSTEP: Hoàn thành / Chưa hoàn thành
  * - ``th_fee_status``
    - Selection
    - Trạng Thái Học Phí: Chưa hoàn thành / Hoàn thành. Thay đổi trigger reset ``th_fee_status_particular``.
  * - ``th_fee_status_particular``
    - Many2one
    - Trạng thái học phí chi tiết (Nộp đủ tại AUM / Nộp đủ tại đối tác / ...)
  * - ``th_learning_status_id``
    - Many2one
    - Tình trạng học tập (``th.student.status``)
  * - ``th_status_detail_id``
    - Many2one
    - Tình Trạng học tập chi tiết (``th.student.status.detail``), domain theo ``th_learning_status_id``
  * - ``th_status_category_id``
    - Many2one
    - Tình trạng gọi SRM (``th.status.category``), tự động cập nhật ``th_last_check`` khi thay đổi
  * - ``th_status_status_detail_id``
    - Many2one
    - Tình trạng chi tiết SRM (``th.status.detail``), domain theo ``th_status_category_id``
  * - ``th_internship_detail_id``
    - Many2one
    - Điều kiện thực tập chi tiết
  * - ``th_exempted_sub``
    - Char
    - Tình trạng miễn môn (text)
  * - ``th_exempted_sub_detail_id``
    - Many2one
    - Tình trạng miễn môn chi tiết (``th.exempted.subject``)
  * - ``th_care_schedule_of_defer``
    - Many2one
    - Lịch chăm sóc bảo lưu/ngừng học
  * - ``th_reason_stop_learning``
    - Char
    - Lý do ngưng học
  * - ``th_stop_learning_date``
    - Date
    - Ngày ngưng học, tự động set khi ``th_status = stop_learning``
  * - ``th_user_id``
    - Many2one(res.users)
    - Người Phụ Trách SRM cố định
  * - ``th_temp_user_id``
    - Many2one(res.users)
    - Người phụ trách tạm thời, chỉ có hiệu lực trong khoảng ``th_start_date`` → ``th_end_date``
  * - ``th_start_date`` / ``th_end_date``
    - Date
    - Thời gian hiệu lực phân công chăm sóc tạm thời
  * - ``th_is_temp_active``
    - Boolean (Compute)
    - Compute: Kiểm tra ngày hiện tại có nằm trong khoảng phân công tạm thời hay không
  * - ``th_last_check``
    - Datetime
    - Thời điểm liên hệ lần cuối, tự động cập nhật khi ghi lognote hoặc thay đổi ``th_status_category_id``
  * - ``th_learning_care_ids``
    - One2many
    - Danh sách phiếu chăm sóc học tập liên kết ngược về sinh viên
  * - ``th_tuition_care_ids``
    - One2many
    - Danh sách phiếu chăm sóc học phí liên kết ngược về sinh viên
  * - ``th_study_result_ids``
    - One2many
    - Kết Quả Học Tập: điểm chuyên cần, điểm kiểm tra, điều kiện thi
  * - ``th_subject_registration_status``
    - Many2one
    - Tình trạng đăng ký môn học
  * - ``th_uuid``
    - Char (UUID)
    - UUID định danh bản ghi sinh viên, phục vụ đồng bộ dữ liệu, sinh tự động khi create.
  * - ``is_vstep``
    - Boolean
    - Cờ phân biệt sinh viên VSTEP. Khi bật: ẩn trường ``th_status`` thường, hiện trường ``th_status_vstep``.
  * - ``th_opportunity_code_crm``
    - Char
    - Mã cơ hội bên CRM, đồng bộ từ CRM
  * - ``th_customer_code_aum``
    - Char
    - Mã khách hàng AUM, đồng bộ từ ``th_partner_id``
  * - ``th_graduation_system_id``
    - Many2one
    - Hệ tốt nghiệp
  * - ``th_owner_id``
    - Many2one
    - Đơn vị sở hữu sinh viên
  * - ``th_source_group_id``
    - Many2one
    - Nhóm nguồn sinh viên
  * - ``sale_order_count``
    - Integer (Compute)
    - Số đơn hàng SRM của sinh viên
  * - ``learning_ticket_count`` / ``tuition_ticket_count``
    - Integer (Compute)
    - Số phiếu học tập / phiếu học phí của sinh viên

**Quan hệ chính:**

.. code-block:: text

  th.student ──Many2one──→ res.partner (th_partner_id - đối tác gốc)
  th.student ──Many2one──→ th.origin (th_origin_id - trường)
  th.student ──Many2one──→ th.major (th_major_id - ngành, domain động)
  th.student ──Many2one──→ res.users (th_user_id - người phụ trách cố định)
  th.student ──Many2one──→ res.users (th_temp_user_id - người phụ trách tạm thời)
  th.student ──One2many──→ th.learning.ticket (th_partner_id)
  th.student ──One2many──→ th.tuition.ticket (th_partner_id)
  th.student ──One2many──→ th.study.result (th_student_id)
  th.student ──One2many──→ sale.order (th_srm_lead_id)

2.2. th.tuition.period (Đợt Thu Học Phí)
--------------------------------------------------------------------

**Mục đích**: Quản lý đợt thu học phí theo kỳ, chứa danh sách sinh viên được import từ file Excel, tự động sinh phiếu học phí và đơn hàng.

**Field quan trọng (custom):**

.. list-table::
  :widths: 30 20 50
  :header-rows: 1

  * - Field
    - Kiểu
    - Mô tả
  * - ``th_status``
    - Selection
    - Trạng thái đợt: Nháp / Đã tạo phiếu học phí / Hoàn thành
  * - ``th_start_date`` / ``th_end_date``
    - Date
    - Thời gian diễn ra đợt thu
  * - ``th_product_id``
    - Many2one
    - Sản phẩm mặc định cho đợt thu
  * - ``th_ballot_type``
    - Many2one
    - Loại phiếu áp dụng cho đợt
  * - ``th_team_user``
    - Selection
    - Cách chia cơ hội: theo Đội nhóm / Cá nhân
  * - ``th_team_id``
    - Many2one
    - Đội nhóm được chọn khi chia theo đội
  * - ``th_individual_id``
    - Many2one(res.users)
    - Cá nhân được chọn khi chia theo cá nhân
  * - ``th_list_student_in_tuition_period_ids``
    - One2many
    - Danh sách sinh viên import trong đợt (model: ``th.list.student.in.tuition.period``)
  * - ``th_tuition_ticket_ids``
    - One2many
    - Các phiếu học phí đã sinh ra từ đợt
  * - ``th_fee_period_type``
    - Selection
    - Loại đợt thu: SRM.HP / SRM.HPBSQT / SRM.HPTT / SRM.HPHL / SRM.LPMM / SRM.LPTL / SRM.HPQP
  * - ``file`` / ``file_name``
    - Binary/Char
    - File Excel import danh sách sinh viên

2.3. th.tuition.ticket (Phiếu Chăm Sóc Học Phí)
--------------------------------------------------------------------

**Mục đích**: Phiếu chăm sóc từng sinh viên trong một đợt thu học phí; tự động sinh đơn hàng ``sale.order``; theo dõi trạng thái thanh toán; cập nhật tình trạng học phí lên ``th.student``.

**Field quan trọng (custom):**

.. list-table::
  :widths: 30 20 50
  :header-rows: 1

  * - Field
    - Kiểu
    - Mô tả
  * - ``th_partner_id``
    - Many2one
    - Sinh viên được chăm sóc (``th.student``)
  * - ``th_tuition_period_id``
    - Many2one
    - Đợt học phí cha
  * - ``th_product_id``
    - Many2one
    - Sản phẩm / học phí
  * - ``th_quantity``
    - Float
    - Số lượng tín chỉ / môn học (constraint: > 0)
  * - ``th_amount``
    - Monetary
    - Số tiền học phí (constraint: > 0). Thay đổi sẽ cập nhật đơn hàng & hóa đơn liên quan.
  * - ``th_semester``
    - Char
    - Kỳ học, đồng bộ sang đơn hàng & hóa đơn khi thay đổi
  * - ``th_fee_status``
    - Selection
    - Trạng Thái Học Phí trên phiếu, đồng bộ ngược lên ``th.student.th_fee_status``
  * - ``th_fee_status_particular_id``
    - Many2one
    - Trạng thái học phí chi tiết; tự động gợi ý theo ``th_origin_id`` khi ``th_fee_status = done``
  * - ``th_status_payment``
    - Boolean (Compute)
    - Compute từ trạng thái thanh toán hóa đơn: True nếu đã thanh toán đủ
  * - ``state``
    - Selection
    - Trạng thái phiếu: Tiếp nhận / Xử lý / Hủy bỏ / Hoàn thành. Tự động chuyển Hoàn thành khi ``th_status_payment = True``.
  * - ``th_subject_ids``
    - Many2many
    - Danh sách môn học, compute hiển thị mã môn và số tín chỉ
  * - ``th_credit_unit_price``
    - Monetary
    - Số tiền của 1 tín chỉ (đơn giá)
  * - ``sale_order_ids``
    - One2many
    - Đơn hàng liên kết từ phiếu
  * - ``th_last_check``
    - Datetime
    - Thời điểm liên hệ lần cuối
  * - ``th_uuid``
    - Char (UUID)
    - UUID định danh phiếu, sinh tự động khi create
  * - ``readonly_domain``
    - Char (JSON)
    - Compute domain readonly: Nếu là SRM User và không phải người chăm sóc phiếu, không được sửa các trường cần bảo vệ
  * - ``th_invoice_id``
    - Many2one
    - Liên kết hóa đơn gốc (Account Move) đã đồng bộ sang B2C. Dùng để truy vết hóa đơn gốc và phục vụ logic reset khi hóa đơn bị xóa.
  * - ``th_is_sync_b2c``
    - Boolean
    - Cờ đánh dấu phiếu đã được đồng bộ sang cổng B2C. Khi True: khi hóa đơn bị xóa, hệ thống tự động reset ``th_invoice_id`` trên phiếu.

2.4. th.learning.period (Đợt Chăm Sóc Học Tập)
--------------------------------------------------------------------

**Mục đích**: Quản lý đợt chăm sóc học tập theo kỳ, import danh sách sinh viên từ Excel, tự động sinh phiếu học tập và phân công người chăm sóc theo cơ chế round-robin (đội nhóm) hoặc cá nhân.

**Field quan trọng (custom):**

.. list-table::
  :widths: 30 20 50
  :header-rows: 1

  * - Field
    - Kiểu
    - Mô tả
  * - ``th_status``
    - Selection
    - Trạng thái đợt: Nháp / Đã tạo phiếu học tập / Hoàn thành
  * - ``th_start_date`` / ``th_end_date``
    - Date
    - Thời gian diễn ra đợt chăm sóc
  * - ``th_origin_id``
    - Many2one
    - Trường filter danh sách sinh viên
  * - ``th_major_id``
    - Many2many
    - Ngành filter
  * - ``th_ballot_type``
    - Many2one
    - Loại phiếu bắt buộc
  * - ``th_team_user``
    - Selection
    - Cách chia: Đội nhóm (round-robin) / Cá nhân
  * - ``th_team_id`` / ``th_individual_id``
    - Many2one
    - Đội nhóm hoặc cá nhân được chọn
  * - ``th_list_student_in_learning_period_ids``
    - One2many
    - Danh sách sinh viên import (model: ``th.list.student.in.learning.period``)
  * - ``th_learning_ticket_ids``
    - One2many
    - Các phiếu học tập đã sinh ra
  * - ``file`` / ``file_name``
    - Binary/Char
    - File Excel import danh sách sinh viên

2.5. th.learning.ticket (Phiếu Chăm Sóc Học Tập)
--------------------------------------------------------------------

**Mục đích**: Phiếu chăm sóc từng sinh viên trong đợt học tập; đồng bộ tình trạng sinh viên (``th_status``, ``th_student_status_particular``...) ngược lên ``th.student`` khi thay đổi.

**Field quan trọng (custom):**

.. list-table::
  :widths: 30 20 50
  :header-rows: 1

  * - Field
    - Kiểu
    - Mô tả
  * - ``th_partner_id``
    - Many2one
    - Sinh viên được chăm sóc
  * - ``th_learning_period_id``
    - Many2one
    - Đợt học tập cha
  * - ``th_status``
    - Selection
    - Tình trạng sinh viên trên phiếu. Thay đổi sẽ đồng bộ ngược lên ``th.student``: set ``th_stop_learning_date`` nếu Ngưng Học.
  * - ``th_status_vstep`` / ``th_on_learning_vstep`` / ``th_stop_learning_vstep`` / ``th_completed_learning_vstep``
    - Selection
    - Tình trạng VSTEP trên phiếu, chỉ hiển thị khi ``is_vstep = True``
  * - ``is_vstep``
    - Boolean
    - Cờ VSTEP trên phiếu, được copy từ ``th.student`` khi tạo
  * - ``th_ballot_status_id``
    - Many2one
    - Trạng thái phiếu học tập, domain động theo ``th_ballot_type``
  * - ``th_student_status_particular``
    - Many2one
    - Tình trạng chi tiết sinh viên, domain động theo ``th_status`` và ``th_stop_learning_particular``
  * - ``th_study_result_ids``
    - One2many
    - Kết Quả Học Tập trên phiếu
  * - ``th_last_check``
    - Datetime
    - Thời điểm liên hệ lần cuối
  * - ``th_uuid``
    - Char (UUID)
    - UUID định danh phiếu, sinh tự động khi create
  * - ``name_id_sequence``
    - Char
    - Số thứ tự phiếu, sinh từ sequence ``th.learning.ticket``

2.6. th.srm.team (Đội Chăm sóc SRM)
--------------------------------------------------------------------

**Mục đích**: Quản lý cấu trúc đội nhóm SRM — Nhóm trưởng, Thành viên, Đội cha — phục vụ cơ chế phân công round-robin và phân quyền record rule.

**Field quan trọng (custom):**

.. list-table::
  :widths: 30 20 50
  :header-rows: 1

  * - Field
    - Kiểu
    - Mô tả
  * - ``user_id``
    - Many2one(res.users)
    - Nhóm trưởng (domain: group_srm_manager)
  * - ``member_ids``
    - Many2many(res.users)
    - Danh sách thành viên đội, domain động theo ``th_parent_id``
  * - ``th_flag``
    - Char (JSON)
    - Cờ round-robin: ``[index_hien_tai, user_id_hien_tai]``. Dùng khi chia cơ hội theo đội.
  * - ``th_parent_id``
    - Many2one
    - Đội cha (để xây dựng cây phòng ban)
  * - ``th_leader_ids``
    - Many2many(res.users) (Compute, recursive)
    - Tất cả người quản lý (nhóm trưởng + nhóm trưởng đội cha), tự động cập nhật khi thay đổi ``user_id`` hoặc ``th_parent_id``

2.7. Các Model cấu hình (Danh mục)
--------------------------------------------------------------------

.. list-table::
  :widths: 30 70
  :header-rows: 1

  * - Model
    - Mục đích & Mô tả
  * - ``th.student.status``
    - Tình trạng học tập (Đang Học, Ngưng Học...). Có ``th_status_detail_ids`` (One2many).
  * - ``th.student.status.detail``
    - Tình trạng học tập chi tiết, liên kết ngược vào ``th.student.status``.
  * - ``th.internship.conditions``
    - Danh mục điều kiện thực tập của sinh viên.
  * - ``th.exempted.subject``
    - Danh mục tình trạng miễn môn.
  * - ``th.status.student.particular``
    - Tình trạng sinh viên chi tiết, phân nhóm theo ``th_status`` / ``th_status_vstep``. Có các trường phân nhánh: ``th_on_learning_vstep``, ``th_stop_learning_vstep``, ``th_completed_learning_vstep``.
  * - ``th.fee.status.particular``
    - Trạng thái học phí chi tiết, phân nhóm theo ``th_fee_status``: undone / done.
  * - ``th.care.schedule.of.defer``
    - Lịch chăm sóc sau bảo lưu.
  * - ``th.subject.registration.status``
    - Tình trạng đăng ký môn học.
  * - ``th.subject``
    - Môn học: ``name``, ``subject_code``, ``number_of_credits``.
  * - ``th.ballot.type``
    - Loại phiếu (Học Phí, Học Tập...). Có ``th_ballot_status_ids`` (One2many).
  * - ``th.ballot.status``
    - Trạng thái phiếu học tập, liên kết ngược vào ``th.ballot.type``.

2.8. Các Model kế thừa & bổ trợ khác
--------------------------------------------------------------------

.. list-table::
  :widths: 30 70
  :header-rows: 1

  * - Model gốc
    - Mục đích kế thừa / Khởi tạo
  * - ``res.partner``
    - Bổ sung ``th_srm_lead_ids`` (One2many → th.student), ``th_lead_srm_count`` (Integer compute), action ``th_action_view_srm_lead()``, onchange ``_onchange_name_srm()`` tự cập nhật tên hồ sơ SRM khi đổi tên partner.
  * - ``sale.order``
    - Bổ sung ``tuition_ticket_id``, ``th_srm_lead_id``, ``th_refund_invoice_srm``, ``th_refunded_invoice_srm``; các trường computed hiển thị thông tin SRM trên đơn hàng.
  * - ``account.move``
    - Bổ sung ``tuition_period_id``, ``th_srm_lead_id``, ``th_srm_major``, ``th_srm_school``, ``th_semester``, ``th_student_code``, ``th_identifier_code``. Tự động gửi message_post lên ``th.student`` và ``th.tuition.ticket`` khi hóa đơn được duyệt.
  * - ``account.payment``
    - Bổ sung ``th_student_code`` để hiển thị mã sinh viên trên thanh toán.
  * - ``mail.message``
    - Bổ sung ``th_student_display_url`` và ``short_description`` (compute); can thiệp ``create()`` để tự động tạo lognote trên ``th.student`` khi có comment trên ``th.tuition.ticket`` hoặc ``th.learning.ticket``.
  * - ``res.users``
    - Bổ sung ``th_manager_of_user_ids`` (Many2many) — danh sách đội trưởng của user, phục vụ phân quyền record rule.
  * - ``th.origin`` (kế thừa từ ``th_setup_parameters``)
    - Bổ sung action ``th_action_view_lead_srm()`` mở danh sách sinh viên SRM theo trường, phân biệt VSTEP / thường.
  * - ``th.university.major``
    - Bổ sung ``th_subject`` (Many2many → th.subject) — môn học liên kết ngành-trường.
  * - ``th.student.profile``
    - Bổ sung ``th_student_id`` liên kết ngược về ``th.student``.
  * - ``th.status.category`` (kế thừa từ ``th_setup_parameters``)
    - Dùng chung cho cấu hình tình trạng gọi SRM (``th_type = srm``).
  * - ``th.status.detail`` (kế thừa từ ``th_setup_parameters``)
    - Ràng buộc không trùng tên.
  * - ``th.list.student.in.tuition.period``
    - Model phụ lưu từng dòng sinh viên import trong đợt học phí.
  * - ``th.list.student.in.learning.period``
    - Model phụ lưu từng dòng sinh viên import trong đợt học tập.
  * - ``th.study.result``
    - Model kết quả học tập: điểm chuyên cần, điểm kiểm tra, điều kiện thi.

3. Logic Nghiệp vụ Chính
====================================================================

3.1. Quản lý Đợt Thu Học Phí & Tự động sinh phiếu/đơn hàng ``[COS-SAM-SRM-004]``
--------------------------------------------------------------------------

**action_create_tuition_ticket()** / Tạo phiếu học phí hàng loạt

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - User click nút "Tạo Phiếu Học Phí" trên ``th.tuition.period``
  * - Logic
    - 1. Duyệt ``th_list_student_in_tuition_period_ids`` (đã import từ Excel).
      2. Tạo ``th.tuition.ticket`` cho từng sinh viên với đầy đủ thông tin: sản phẩm, số lượng, học phí, kỳ, người chăm sóc, môn học.
      3. Chunk 100 bản ghi, gọi ``with_delay()`` → ``action_create_sale_order()`` để tạo ``sale.order`` SRM cho mỗi phiếu.
      4. Cập nhật ``th_status`` đợt sang ``posted`` sau khi tạo xong.
      5. Nếu không có sinh viên import → báo lỗi validation.

**action_create_sale_order()** / Tạo đơn hàng SRM

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - Được gọi bên trong ``action_create_tuition_ticket()`` qua ``with_delay()``
  * - Logic
    - 1. Lọc các phiếu học phí chưa có đơn hàng và có sản phẩm.
      2. Tạo ``sale.order`` với ``state = 'sale'``, ``th_sale_order = 'srm'``, liên kết ``tuition_ticket_id`` và ``th_srm_lead_id``.
      3. Prefix tên đơn: ``SRM-{sequence}`` để phân biệt với đơn hàng thường.

3.2. Quản lý Trạng thái Học Phí & Hoàn tiền ``[COS-SAM-SRM-004, 009, 010]``
--------------------------------------------------------------------------

**_compute_th_status_payment()** / Compute tình trạng thanh toán

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Logic
    - 1. Lấy tất cả ``invoice_ids`` từ ``sale_order_ids``.
      2. Kiểm tra ``th_payment_status`` trên từng hóa đơn: nếu có bất kỳ hóa đơn nào có ``not_paid`` → trả False. Ngược lại True.
      3. Khi ``th_status_payment`` chuyển True và phiếu chưa ở ``completed`` → tự động chuyển trạng thái phiếu sang Hoàn thành.

**_auto_set_fee_status_particular_done()** / Tự động gợi ý trạng thái HP chi tiết

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - ``onchange`` hoặc ``write`` thay đổi ``th_fee_status = done`` (trên cả ``th.tuition.ticket`` và ``th.student``)
  * - Logic
    - 1. Tra bảng mapping ``_DONE_FEE_STATUS_PARTICULAR_BY_ORIGIN``: ``TNU/TNUT → Nộp đủ tại AUM``, ``AOF → Nộp đủ tại đối tác``...
      2. Tự động gán ``th_fee_status_particular_id`` phù hợp dựa trên ``th_origin_id`` của sinh viên.

**Wizard th.refund.invoice.srm** / Hoàn tiền học phí

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - User click nút "Hoàn tiền" trên ``sale.order`` SRM
  * - Logic
    - 1. Kiểm tra hóa đơn chưa thanh toán → báo lỗi. Số tiền hoàn = 0 → báo lỗi.
      2. Chọn phương thức: Hoàn một phần / Hoàn dư / Hoàn toàn bộ.
      3. Compute ``th_refund_money`` dựa trên ``th_receive_amount`` đã nhận và ``th_refund_amount`` đã hoàn.
      4. Tạo reversal move qua ``_reverse_moves()``; tạo dòng hoàn với sản phẩm hoàn tiền.
      5. Gửi message_post thông báo lên ``th.student`` và ``th.tuition.ticket``.
      6. Cập nhật ``th_refunded_invoice_srm`` trên ``sale.order``.

**th.tuition.ticket write()** / Cập nhật số tiền & số lượng từ phiếu

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - User thay đổi ``th_quantity`` hoặc ``th_amount`` trên ``th.tuition.ticket``
  * - Ràng buộc kiểm tra
    - 1. Nếu hóa đơn liên kết (``sale_order_ids.invoice_ids``) đã có ``th_payment_status = True`` (đã thanh toán) → báo lỗi ValidationError, không cho sửa.
      2. SRM User không phải người chăm sóc phiếu → toàn bộ trường bị khóa readonly qua ``readonly_domain``.
      3. Số lượng và số tiền phải > 0.
  * - Logic
    - 1. Nếu có thay đổi ``th_quantity``: cập nhật ``product_uom_qty`` trên ``sale.order.line`` và ``quantity`` trên ``account.move.line``.
      2. Nếu có thay đổi ``th_quantity`` hoặc ``th_amount``: cập nhật ``price_unit`` trên cả ``sale.order.line`` và ``account.move.line``.
      3. Nếu ``th_semester`` thay đổi: đồng bộ lên ``th_semester`` của ``sale.order`` và ``account.move``.
      4. Nếu ``th_fee_status`` thay đổi: đồng bộ lên ``th.student.th_fee_status``.
      5. Nếu ``th_fee_status_particular_id`` thay đổi: đồng bộ lên ``th.student.th_fee_status_particular``.
      6. Nếu ``th_status_payment = True`` và phiếu chưa ``completed``: tự động chuyển sang ``completed``.

**Wizard th.change.quantity.wizard** / Cập nhật số lượng hàng loạt

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - User chọn nhiều phiếu trên danh sách → click "Cập Nhật Số Lượng" (button header trên tree view ``th.tuition.ticket``)
  * - Logic
    - 1. Kiểm tra quyền: SRM User không phải người chăm sóc phiếu + không phải Manager/Admin → báo lỗi.
      2. Validate: ``th_quantity > 0``.
      3. Gán ``th_quantity`` cho tất cả phiếu đã chọn → trigger ``write()`` → tự động cập nhật SO và Invoice.

**Wizard th.change.fee.status.wizard** / Cập nhật trạng thái học phí hàng loạt

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - User chọn nhiều phiếu → click "Cập Nhật Trạng Thái Học Phí" (button header trên tree view ``th.tuition.ticket``)
  * - Logic
    - 1. Kiểm tra quyền: SRM User không phải người chăm sóc phiếu + không phải Manager/Admin → báo lỗi.
      2. Cập nhật ``th_fee_status`` và ``th_fee_status_particular_id`` cho tất cả phiếu đã chọn.

3.3. Quản lý Đợt Học Tập & Phân công Round-Robin ``[COS-SAM-SRM-007, 008]``
--------------------------------------------------------------------------

**action_create_learning_ticket()** / Tạo phiếu học tập & phân công round-robin

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - User click nút "Tạo Phiếu Học Tập" trên ``th.learning.period``
  * - Logic
    - 1. Duyệt ``th_list_student_in_learning_period_ids`` đã import.
      2. Nếu ``th_team_user = individual``: gán ``th_user_id = th_individual_id`` cho mọi phiếu.
      3. Nếu ``th_team_user = team``: đọc ``th_flag`` (JSON: ``[index, user_id]``) từ ``th.srm.team``; round-robin gán từng sinh viên cho ``member_ids[index]``; tăng index và ghi lại ``th_flag``.
      4. Copy toàn bộ thông tin tình trạng sinh viên (bao gồm các trường VSTEP) sang phiếu học tập.
      5. Cập nhật ``th_status`` đợt sang ``created_ticket``.

**th.learning.ticket write()** / Đồng bộ trạng thái VSTEP

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - User thay đổi trạng thái trên phiếu học tập
  * - Logic
    - 1. Thay đổi ``th_status`` → đồng bộ ngược lên ``th_partner_id.th_status``. Nếu giá trị là ``stop_learning``: set ``th_stop_learning_date = today``; ngược lại reset ``th_stop_learning_date = False``.
      2. Thay đổi ``th_student_status_particular`` → đồng bộ ngược lên ``th_partner_id``.
      3. Thay đổi ``th_status_category_id`` → đồng bộ ngược lên ``th_partner_id``.
      4. Thay đổi ``th_internship_detail_id`` / ``th_exempted_sub`` / ``th_exempted_sub_detail_id`` → đồng bộ ngược.
      5. Thay đổi ``th_care_schedule_of_defer`` / ``th_reason_stop_learning`` / ``th_stop_learning_date`` → đồng bộ ngược.

**_compute_th_is_current_care_user()** / Kiểm tra người chăm sóc phiếu hiện tại

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Logic
    - ``th_is_current_care_user = (th_user_id == current_user)`` — Boolean compute dùng để khóa/mở khóa trường ``th_cc_vstep_status`` trên giao diện.
  * - Áp dụng
    - SRM User chỉ được phép sửa ``th_cc_vstep_status`` khi ``th_is_current_care_user = True``.

3.4. Quản lý Import Excel Danh sách Sinh viên ``[COS-SAM-SRM-004, 005]``
--------------------------------------------------------------------------

**action_import_student_list()** (trên ``th.tuition.period``) / Import HP từ Excel

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - User upload file Excel và click "Import"
  * - Logic
    - 1. Parse file Excel (14 cột chuẩn: mã KH, họ tên, mã SV, mã định danh, lớp, mã sản phẩm, số lượng, đơn giá, kỳ, người chăm sóc...).
      2. Validate: mã sản phẩm tồn tại, số lượng/giá là số > 0, tài khoản caregiver tìm được (unique), mã SV tồn tại và không trùng.
      3. Check sinh viên không thuộc VSTEP (không import chung đợt với VSTEP).
      4. Resolve mã môn học → ID, gán vào ``th_subject_ids`` (Many2many).
      5. Reset ``th_fee_status`` sinh viên sang False trước khi import.
      6. Tạo ``th.list.student.in.tuition.period`` cho mỗi dòng.

**action_import_student_learning_list()** (trên ``th.learning.period``) / Import HT từ Excel

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - User upload file Excel và click "Import"
  * - Logic
    - 1. Parse file Excel (mã SV, họ tên, mã Trường, khóa, lớp...).
      2. Validate: mã SV tồn tại và không trùng.
      3. Tạo ``th.list.student.in.learning.period`` cho mỗi dòng.

3.5. Phân công tạm thời & Cron tự động thu hồi ``[COS-SAM-SRM-006]``
--------------------------------------------------------------------------

**_cron_revert_temp_assignments()** / Cron tự động thu hồi phân công tạm thời

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - Cron chạy định kỳ hàng ngày
  * - Logic
    - 1. Tìm tất cả ``th.student`` có ``th_temp_user_id != False`` và ``th_end_date < today``.
      2. Clear ``th_temp_user_id``, ``th_start_date``, ``th_end_date`` → thu hồi phân công tạm thời.

**_compute_temp_state()** / Kiểm tra phân công tạm thời đang hiệu lực

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Logic
    - ``th_is_temp_active = (th_temp_user_id != False) AND (th_start_date <= today <= th_end_date)``

3.6. Đồng bộ dữ liệu & Tạo UUID ``[COS-SAM-SRM-006]``
--------------------------------------------------------------------------

**post-migrate (v16.0.07032026)** / Migration sinh UUID cho dữ liệu cũ

.. list-table::
  :widths: 15 85
  :header-rows: 1

  * - Mục
    - Nội dung
  * - Trigger
    - Chạy khi nâng cấp module lên version 16.0.07032026
  * - Logic
    - 1. Với mỗi bảng ``th_student``, ``th_tuition_ticket``, ``th_learning_ticket``: tìm bản ghi có ``th_uuid IS NULL`` → sinh UUID mới.
      2. Xử lý trùng lặp UUID: nếu có nhiều bản ghi cùng UUID → sinh UUID mới cho các bản ghi trùng (giữ bản ghi đầu tiên theo id).

4. Mở rộng & Ghi đè (Odoo Inheritance)
====================================================================

4.1. ``th.student`` (model khởi tạo chính)
--------------------------------------------------------------------

**Hàm ghi đè / mở rộng:**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``_prepare_address_values_from_partner()``
    - Bổ sung logic sync địa chỉ từ ``res.partner`` (street, city, state, country) sang ``th.student``.
  * - ``_prepare_address_values_from_partner_none_store()``
    - Bổ sung sync các trường non-store: th_street, th_ward, th_district, th_gender, th_birthday, th_religion, th_ethnicity, th_place_of_birth.
  * - ``write()``
    - Can thiệp: set ``th_last_check`` = today khi thay đổi ``th_status_category_id``; set ``th_stop_learning_date`` khi ``th_status = stop_learning``; truyền ``th_old_partner_id`` khi thay đổi ``th_partner_id``.
  * - ``unlink()``
    - Khi xóa bản ghi cuối cùng của sinh viên → reset ``th_check_module = True`` trên ``res.partner``.

**Hàm khởi tạo (model mới):**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``create()``
    - Sinh ``th_uuid`` tự động; tự sinh ``name`` = ``[th_code] partner.name``; đồng bộ ``th_customer_code_aum`` từ ``th_partner_id``; kiểm tra trùng ``th_student_code`` → raise ValidationError.
  * - ``_cron_revert_temp_assignments()``
    - Cron chạy hàng ngày, thu hồi phân công tạm thời hết hạn.
  * - ``action_select_student_create_learning_period()``
    - Thêm sinh viên đã chọn vào ``th.learning.period`` hiện tại (gọi từ action window).

**View thay đổi:**

- ``student.xml``: Form/Tree/Search view chính của ``th.student`` với các tab: Thông tin chung, Học tập, Học phí, Phiếu chăm sóc. Các nút hành động: Tạo phiếu thủ công, Import kết quả học tập, Cập nhật kỳ học, Cập nhật trạng thái sinh viên.

4.2. ``res.partner`` (từ module gốc ``base``)
--------------------------------------------------------------------

**Hàm ghi đè:**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``_onchange_name_srm()``
    - Khi đổi tên partner → tự động cập nhật lại ``name`` trên ``th.student`` giữ nguyên prefix ``[th_code]``.

**Hàm khởi tạo (model mới):**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``th_action_view_srm_lead()``
    - Action mở danh sách ``th.student`` liên kết với partner hiện tại.

4.3. ``sale.order`` (từ module gốc ``sale_management``)
--------------------------------------------------------------------

**Hàm ghi đè:**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``create()``
    - Nếu có ``tuition_ticket_id`` → gọi ``action_confirm()`` ngay sau khi tạo để tự động xác nhận đơn hàng SRM.

**Hàm khởi tạo (model mới):**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``action_show_popup_refund_srm()``
    - Mở wizard hoàn tiền SRM.
  * - ``action_view_tuition_ticket_from_sale_order()``
    - Mở form phiếu học phí liên kết.

4.4. ``account.move`` (từ module gốc ``account``)
--------------------------------------------------------------------

**Hàm ghi đè:**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``create()``
    - Khi ``account_move_from_srm = True``: tự động điền ``th_srm_lead_id``, ``th_semester``, ``th_srm_major``, ``th_srm_school``, ``th_student_code``, ``th_identifier_code`` từ ``sale.order`` gốc.
  * - ``action_post()``
    - Khi ``th_account_move = 'srm'`` và ``move_type = out_invoice``: gửi message_post thông báo tạo hóa đơn lên ``th.student`` và ``th.tuition.ticket``.
  * - ``_compute_th_payment_status()``
    - Mở rộng logic thanh toán SRM: cập nhật ``th_fee_status`` trên phiếu và sinh viên dựa trên trạng thái thanh toán hóa đơn. Xử lý hoàn tiền khi ``reversed_entry_id`` tồn tại.
  * - ``unlink()``
    - Trước khi xóa hóa đơn: reset ``th_invoice_id`` trên ``th.tuition.ticket``.

**Hàm khởi tạo (model mới):**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``_compute_expiration_date_of_ticket()``
    - Compute ngày hết hạn từ ``sale.order.th_expiration_date_of_ticket``.
  * - ``_compute_th_crm_code_srm()``
    - Compute mã cơ hội CRM từ ``th_srm_lead_id``.
  * - ``_compute_responsibly_srm()``
    - Compute nhân viên kinh doanh từ ``sale.order.th_responsibly``.

4.5. ``mail.message`` (từ module gốc ``mail``)
--------------------------------------------------------------------

**Hàm ghi đè:**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``create()``
    - Can thiệp: khi tạo message kiểu ``comment`` trên ``th.tuition.ticket`` hoặc ``th.learning.ticket`` → tự động tạo bản sao message trên ``th.student`` tương ứng; đồng thời cập nhật ``th_last_check`` trên cả phiếu và sinh viên.

4.6. ``th.srm.team`` (model khởi tạo)
--------------------------------------------------------------------

**Hàm khởi tạo (model mới):**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``create()``
    - Khởi tạo ``th_flag = [0, False]``; cập nhật ``th_manager_of_user_ids`` trên nhóm trưởng và các thành viên để thiết lập quan hệ quản lý.
  * - ``write()``
    - Khi thay đổi ``member_ids``: cập nhật ``th_manager_of_user_ids`` trên user được thêm vào / xóa đi. Cập nhật round-robin flag khi danh sách thành viên thay đổi. Khi thay đổi ``user_id``: xóa quyền quản lý cũ, thêm quyền mới trên các thành viên.

4.7. ``th.origin`` (từ module gốc ``th_setup_parameters``)
--------------------------------------------------------------------

**Hàm khởi tạo (model mới):**

.. list-table::
  :header-rows: 1
  :widths: 35 65

  * - Hàm
    - Thay đổi so với gốc
  * - ``th_action_view_lead_srm()``
    - Mở danh sách sinh viên SRM thuộc trường; phân biệt view VSTEP / thường bằng ``is_vstep``.

4.8. Tổng hợp các model kế thừa khác
--------------------------------------------------------------------

.. list-table::
  :header-rows: 1
  :widths: 30 70

  * - Model gốc
    - Thay đổi chính
  * - ``res.users``
    - Bổ sung ``th_manager_of_user_ids`` (Many2many) — danh sách đội trưởng, phục vụ phân quyền record rule.
  * - ``th.university.major``
    - Bổ sung ``th_subject`` (Many2many → th.subject) — môn học liên kết ngành-trường.
  * - ``th.student.profile``
    - Bổ sung ``th_student_id`` liên kết ngược về ``th.student``.
  * - ``th.status.category``
    - Dùng chung cho tình trạng gọi SRM, domain filter ``th_type = 'srm'``.
  * - ``th.status.detail``
    - Ràng buộc không trùng tên (``_constraint_name``).

5. Phân quyền
====================================================================

5.1. Module Category & Groups
--------------------------------------------------------------------

.. list-table::
  :header-rows: 1
  :widths: 30 70

  * - Group (XML ID)
    - Quyền chính
  * - **``th_srm.group_srm_user``** (Nhân viên SRM)
    - Được phép tạo/sửa các phiếu học phí/học tập và hồ sơ sinh viên mà mình là người phụ trách. Được phép tạo đơn hàng, hóa đơn SRM.
  * - **``th_srm.group_srm_manager``** (Trưởng nhóm SRM)
    - Quản lý đội nhóm, thấy toàn bộ hồ sơ thuộc đội. Có quyền xem và sửa tất cả record (domain: ``[(1,'=',1)]``). Implied từ ``group_srm_user``.
  * - **``th_srm.group_srm_admin``** (Quản trị viên SRM)
    - Toàn quyền SRM, không giới hạn domain. Implied từ ``group_srm_manager``.

5.2. Record Rules (Domain-based Access Control)
--------------------------------------------------------------------

.. list-table::
  :header-rows: 1
  :widths: 20 25 35 20

  * - Model
    - Tên rule (XML ID)
    - Cấu hình (Domain/Permission)
    - Áp dụng cho (Group)
  * - ``th.student``
    - ``srm_student_group_user_rule``
    - Domain: ``['|','|', (th_user_id, =, user.id), (th_temp_user_id, =, user.id), (th_origin_id.th_program_management_ids, in, user.id)]``
      (Chỉ thấy sinh viên mình phụ trách / phụ trách tạm thời / thuộc chương trình mình quản lý)
    - ``group_srm_user``
  * - ``th.student``
    - ``srm_student_group_manager_rule``
    - Domain: ``[(th_user_id.th_manager_of_user_ids, =, user.id)]``
      (Chỉ thấy sinh viên của user có đội trưởng là user hiện tại)
    - ``group_srm_manager``
  * - ``th.student``
    - ``srm_student_group_admin_rule``
    - Domain: ``[(1,'=',1)]`` (Toàn quyền)
    - ``group_srm_admin``
  * - ``th.tuition.period``
    - ``srm_th_tuition_period_rule_user``
    - Domain: ``['|','|', (th_user_id, =, user.id), (th_individual_id, =, user.id), (th_team_id.member_ids, in, user.ids)]``
    - ``group_srm_user``
  * - ``th.tuition.period``
    - ``srm_th_tuition_period_rule_manager/admin``
    - Domain: ``[(1,'=',1)]``
    - ``group_srm_manager``, ``group_srm_admin``
  * - ``th.tuition.ticket``
    - ``srm_tuition_group_user_rule``
    - Domain: ``['|','|','|', (th_user_id, =, user.id), (th_partner_id.th_temp_user_id, =, user.id), (th_create_period, =, user.id), (th_partner_id.th_user_id, =, user.id)]``
    - ``group_srm_user``
  * - ``th.tuition.ticket``
    - ``srm_tuition_group_manager/admin_rule``
    - Domain: ``[(1,'=',1)]``
    - ``group_srm_manager``, ``group_srm_admin``
  * - ``th.learning.period``
    - ``srm_th_learning_period_rule_*``
    - Tương tự ``th.tuition.period``
    - ``group_srm_user/manager/admin``
  * - ``th.learning.ticket``
    - ``srm_learning_group_user_rule``
    - Domain: ``['|','|', (th_user_id, =, user.id), (th_partner_id.th_temp_user_id, =, user.id), (th_create_period, =, user.id)]``
    - ``group_srm_user``
  * - ``sale.order`` (SRM)
    - ``srm_sale_order_group_user_rule``
    - Domain: ``['|','|','|','|', (user_id, =, user.id), (create_uid, =, user.id), (th_responsibly, =, user.id), (th_srm_lead_id.th_user_id, =, user.id), (th_srm_lead_id.th_temp_user_id, =, user.id)]``
    - ``group_srm_user``
  * - ``sale.order`` (SRM)
    - ``srm_sale_order_group_manager/admin_rule``
    - Domain: ``[(1,'=',1)]``
    - ``group_srm_manager``, ``group_srm_admin``

5.3. Access Control List (ir.model.access.csv)
--------------------------------------------------------------------

Quy ước cột: ``perm_read / perm_create / perm_write / perm_unlink`` (1 = có quyền, 0 = không).

**Nhóm A — Models chính (phân quyền theo group):**

.. list-table::
  :header-rows: 1
  :widths: 25 30 20 25

  * - Object
    - ACL ID
    - Group
    - R / C / W / D
  * - ``th.student``
    - ``access_th_student_user``
    - ``group_srm_user``
    - 1 / 1 / 1 / 1
  * - ``th.student``
    - ``access_th_student_manager``
    - ``group_srm_manager``
    - 1 / 1 / 1 / 1
  * - ``th.student``
    - ``access_th_student_admin``
    - ``group_srm_admin``
    - 1 / 1 / 1 / 1
  * - ``th.tuition.ticket``
    - ``access_model_th_tuition_ticket``
    - (public — no group)
    - 1 / 1 / 0 / 1
  * - ``th.tuition.ticket``
    - ``access_model_th_tuition_ticket_admin``
    - ``group_srm_admin``
    - 1 / 1 / 1 / 1
  * - ``th.learning.ticket``
    - ``access_model_th_learning_ticket``
    - (public — no group)
    - 1 / 1 / 0 / 1
  * - ``sale.order`` (th_srm fields)
    - ``access_th_srm_sale_order``
    - ``group_srm_user``
    - 1 / 1 / 1 / 0
  * - ``account.move`` (th_srm fields)
    - ``access_th_srm_account_move``
    - ``group_srm_user``
    - 1 / 1 / 1 / 0

**Nhóm B — Models cấu hình & phụ (public, no group):**

.. list-table::
  :header-rows: 1
  :widths: 35 35 30

  * - Object
    - ACL ID
    - R / C / W / D
  * - ``th.tuition.period``
    - ``access_model_th_tuition_period``
    - 1 / 1 / 1 / 1
  * - ``th.learning.period``
    - ``access_model_th_learning_period``
    - 1 / 1 / 1 / 1
  * - ``th.srm.team``
    - ``access_model_th_srm_team``
    - 1 / 1 / 1 / 1
  * - ``th.student.status``
    - ``access_model_th_student_status``
    - 1 / 1 / 1 / 1
  * - ``th.student.status.detail``
    - ``access_model_th_student_status_detail``
    - 1 / 1 / 1 / 1
  * - ``th.study.result``
    - ``access_model_th_study_result``
    - 1 / 1 / 1 / 1
  * - ``th.subject``
    - ``access_model_th_subject``
    - 1 / 1 / 1 / 1
  * - ``th.ballot.type``
    - ``access_model_ballot_type``
    - 1 / 1 / 1 / 1
  * - ``th.ballot.status``
    - ``access_model_ballot_status``
    - 1 / 1 / 1 / 1
  * - ``th.internship.conditions``
    - ``access_internship_conditions``
    - 1 / 1 / 1 / 1
  * - ``th.exempted.subject``
    - ``access_exempted_subject``
    - 1 / 1 / 1 / 1
  * - ``th.status.student.particular``
    - ``access_status_student_particular``
    - 1 / 1 / 1 / 1
  * - ``th.fee.status.particular``
    - ``access_fee_status_particular``
    - 1 / 1 / 1 / 1
  * - ``th.care.schedule.of.defer``
    - ``access_care_schedule_of_defer``
    - 1 / 1 / 1 / 1
  * - ``th.subject.registration.status``
    - ``access_subject_registration_status``
    - 1 / 1 / 1 / 1
  * - ``th.list.student.in.tuition.period``
    - ``access_model_th_list_student_in_tuition_period``
    - 1 / 1 / 1 / 1
  * - ``th.list.student.in.learning.period``
    - ``access_model_th_list_student_in_learning_period``
    - 1 / 1 / 1 / 1
  * - ``th.refund.invoice.srm``
    - ``access_th_refund_invoice_srm``
    - 1 / 1 / 1 / 1

**Nhóm C — Wizards (public, no group):**

.. list-table::
  :header-rows: 1
  :widths: 35 40 25

  * - Object
    - ACL ID
    - R / C / W / D
  * - ``th.tuition.period.wizard``
    - ``access_model_th_tuition_period_wizard``
    - 1 / 1 / 1 / 1
  * - ``srm.assign.leads`` (chia cơ hội)
    - ``access_model_srm_share_opportunities_wizard``
    - 1 / 1 / 1 / 1
  * - ``th.change.status.student.wizard``
    - ``access_model_th_change_status_student_wizard``
    - 1 / 1 / 1 / 1
  * - ``th.change.semester.wizard``
    - ``access_model_th_change_semester_wizard``
    - 1 / 1 / 1 / 1
  * - ``th.change.fee.status.wizard``
    - ``access_model_th_change_fee_status_wizard``
    - 1 / 1 / 1 / 1
  * - ``th.change.quantity.wizard``
    - ``access_model_th_change_quantity_wizard``
    - 1 / 1 / 1 / 1
  * - ``th.student.temp.assignment``
    - ``access_model_th_student_temp_assignment``
    - 1 / 1 / 1 / 1
  * - ``th.import.study.result``
    - ``access_model_srm_import_wizard``
    - 1 / 1 / 1 / 0
  * - ``import.learning.results.wizard``
    - ``access_model_import_learning_results_wizard``
    - 1 / 1 / 1 / 1
  * - ``th.check.exam.conditions.wizard``
    - ``access_model_th_check_exam_conditions_wizard``
    - 1 / 1 / 1 / 1

**Nhóm D — Account/Product readonly (group_srm_user, không write/unlink):**

.. list-table::
  :header-rows: 1
  :widths: 35 35 30

  * - Object
    - ACL ID
    - R / C / W / D
  * - ``account.move.line``
    - ``access_th_srm_account_move_line``
    - ``group_srm_user``: 1 / 1 / 1 / 1
  * - ``account.journal``
    - ``access_th_srm_account_journal``
    - ``group_srm_user``: 1 / 1 / 1 / 1
  * - ``account.partial.reconcile``
    - ``access_th_srm_account_partial_reconcile``
    - ``group_srm_user``: 1 / 1 / 1 / 1
  * - ``account.account.tag``
    - ``access_th_srm_account_account_tag``
    - ``group_srm_user``: 1 / 1 / 1 / 1
  * - ``product.product``
    - ``access_th_srm_product_product``
    - ``group_srm_user``: 1 / 0 / 0 / 0 (read only)
  * - ``product.template``
    - ``access_th_srm_product_template``
    - ``group_srm_user``: 1 / 0 / 0 / 0 (read only)

5.4. Menu-Permission Mapping
--------------------------------------------------------------------
Hệ thống menu điều hướng SRM được khai báo trong ``views/menu.xml``, gắn với các ir.actions.act_window tương ứng.

.. list-table::
  :header-rows: 1
  :widths: 35 25 40

  * - Menu (ir.ui.menu id)
    - Role
    - Action / Model
  * - ``menu_srm_root`` (SRM)
    - ``group_srm_user`` - Quyền Nhân viên
    - Root menu
  * - Sinh Viên (``srm_menu_student``) — container menu
    - ``group_srm_user`` - Quyền Nhân viên
    - Container chứa: Danh Sách Sinh Viên, Kho Tiếp Nhận, Danh Sách Toàn Bộ, Đơn hàng
  * - Học Phí (``srm_menu_tuition_root``) — container menu
    - ``group_srm_user`` - Quyền Nhân viên
    - Container chứa: Đợt Chăm Sóc Học Phí, Phiếu Chăm Sóc Học Phí
  * - Học Tập (``srm_menu_learning_root``) — container menu
    - ``group_srm_user`` - Quyền Nhân viên
    - Container chứa: Đợt Chăm Sóc Học Tập, Phiếu Chăm Sóc Học Tập
  * - Kiểm tra (``menu_th_checking``) — container menu
    - ``group_srm_user`` - Quyền Nhân viên
    - Container chứa: Kiểm tra tương tác, Kiểm tra điều kiện thi
  * - Sinh Viên > Danh Sách Sinh Viên (``srm_menu_student_list``)
    - ``group_srm_user`` - Quyền Nhân viên
    - ``th_university_view_kanban_action_main_srm`` → ``th.university`` (Kanban → action → ``th.student``)
  * - Sinh Viên > Kho Tiếp Nhận (``srm_menu_student_warehouse``)
    - ``group_srm_user`` - Quyền Nhân viên
    - ``action_menu_student_warehouse`` → ``th.student`` (domain: ``th_semester = False``)
  * - Sinh Viên > Danh Sách Toàn Bộ Sinh Viên (``srm_menu_all_student_for_manager``)
    - ``group_srm_manager`` - Quyền Trưởng nhóm
    - ``action_menu_all_student_for_manager`` → ``th.student`` (domain: ``th_semester != False``)
  * - Sinh Viên > Đơn hàng (``srm_menu_sale_order_srm``)
    - ``group_srm_user`` - Quyền Nhân viên
    - ``th_srm_sale_orders_action`` → ``sale.order`` (domain: ``th_sale_order = 'srm'``)
  * - Học Phí > Đợt Chăm Sóc Học Phí (``srm_menu_tuition_period``)
    - ``group_srm_manager`` - Quyền Trưởng nhóm
    - ``srm_action_tuition_period`` → ``th.tuition.period``
  * - Học Phí > Phiếu Chăm Sóc Học Phí (``srm_menu_tuition_ticket``)
    - ``group_srm_user`` - Quyền Nhân viên
    - ``srm_action_tuition_ticket`` → ``th.tuition.ticket``
  * - Học Tập > Đợt Chăm Sóc Học Tập (``srm_menu_learning_period``)
    - ``group_srm_manager`` Quyền Trưởng nhóm
    - ``srm_action_learning_period`` → ``th.learning.period``
  * - Học Tập > Phiếu Chăm Sóc Học Tập (``srm_menu_learning_ticket``)
    - ``group_srm_user`` - Quyền Nhân viên
    - ``srm_action_learning_ticket`` → ``th.learning.ticket``
  * - Kiểm tra > Kiểm tra tương tác nhân viên (``th_check_interact_menu``)
    - ``group_srm_user`` - Quyền Nhân viên
    - ``th_check_interact_action`` → wizard ``th.check.interact.wizard``
  * - Kiểm tra > Kiểm tra điều kiện thi (``th_check_exam_conditions_menu``)
    - ``group_srm_user`` - Quyền Nhân viên
    - ``th_check_exam_conditions_action`` → wizard ``th.check.exam.conditions.wizard``
  * - Cấu Hình (``srm_menu_config``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - Container menu — chứa các submenu danh mục cấu hình SRM
  * - Cấu Hình > Học tập (``srm_menu_learning``) — sub-container menu
    - ``group_srm_admin`` - Quyền Quản trị viên
    - Container chứa: Loại phiếu, Trạng thái phiếu học tập
  * - Cấu Hình > Tình trạng học tập (``srm_menu_student_status``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_student_status`` → ``th.student.status``
  * - Cấu Hình > Tình trạng học tập chi tiết (``srm_menu_status_detail``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_status_detail`` → ``th.student.status.detail``
  * - Cấu Hình > Đội Chăm Sóc (``srm_menu_team``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_srm_team`` → ``th.srm.team``
  * - Cấu Hình > Môn học (``srm_menu_subject``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_subject`` → ``th.subject``
  * - Cấu Hình > Học tập > Loại phiếu (``srm_menu_ballot_type``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_ballot_type`` → ``th.ballot.type``
  * - Cấu Hình > Học tập > Trạng thái phiếu HT (``srm_menu_ballot_status``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_ballot_status`` → ``th.ballot.status``
  * - Cấu Hình > Chi tiết tình trạng học tập (``srm_menu_status_categ``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``th_setup_parameters.th_status_detail_view_act`` → ``th.status.category``
  * - Cấu Hình > Điều kiện thực tập (``srm_menu_internship_conditions``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_internship_conditions`` → ``th.internship.conditions``
  * - Cấu Hình > Tình trạng miễn môn (``srm_menu_exempted_subject``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_exempted_subject`` → ``th.exempted.subject``
  * - Cấu Hình > Chi tiết tình trạng sinh viên (``srm_menu_status_student_detail``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_status_student_particular`` → ``th.status.student.particular``
  * - Cấu Hình > Chi tiết tình trạng sinh viên VSTEP (``srm_menu_status_student_vstep``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_status_student_vstep`` → ``th.status.student.particular`` (view VSTEP)
  * - Cấu Hình > Chi tiết trạng thái học phí (``srm_menu_fee_status_particular``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_fee_status_particular`` → ``th.fee.status.particular``
  * - Cấu Hình > Lịch chăm sóc sau bảo lưu (``srm_menu_care_schedule_of_defer``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_care_schedule_of_defer`` → ``th.care.schedule.of.defer``
  * - Cấu Hình > Tình trạng đăng ký môn (``srm_menu_subject_registration_status``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``action_menu_subject_registration_status`` → ``th.subject.registration.status``
  * - Cấu Hình > Tình trạng gọi (``srm_menu_th_status_category_view_srm_act``)
    - ``group_srm_admin`` - Quyền Quản trị viên
    - ``th_status_category_view_srm_act`` → ``th.status.category`` (domain: ``th_type = 'srm'``)

6. Tích hợp Kỹ thuật
====================================================================

.. list-table::
  :header-rows: 1
  :widths: 20 15 65

  * - Module
    - Hướng
    - Cơ chế kỹ thuật
  * - ``th_setup_parameters``
    - ``th_srm`` ← Module cấu hình
    - ``th_setup_parameters.th_srm_module`` được activate trong ``data/th_setup_data.xml``; các model danh mục (``th.status.category``, ``th.status.detail``) được kế thừa từ module này.
  * - ``th_contact`` / ``res.partner``
    - ``th_srm`` ← Đối tác
    - ``th.student`` liên kết Many2one → ``res.partner``; đồng bộ địa chỉ, tên, email, điện thoại; onchange tên trên partner tự cập nhật tên trên ``th.student``.
  * - ``account`` / ``sale_management``
    - ``th_srm`` → Đơn hàng / Hóa đơn
    - Tự động tạo ``sale.order`` khi tạo ``th.tuition.ticket``; tự động tạo ``account.move`` (hóa đơn) khi xác nhận đơn hàng; compute ``th_payment_status`` từ ``account.move``; hoàn tiền qua ``th.refund.invoice.srm`` tạo reversal move.
  * - ``th_queue_job``
    - ``th_srm`` → Background Job
    - ``action_create_sale_order()`` sử dụng ``with_delay(channel='root.transaction')`` để xử lý hàng loạt (chunk 100) mà không blocking request chính.
  * - ``mail``
    - ``th_srm`` → Mail Engine
    - Khi gửi comment trên phiếu học phí/học tập → tự động tạo lognote trên ``th.student``; gửi message_post thông báo hóa đơn/thanh toán/hoàn tiền.
  * - ``form_readonly``
    - ``th_srm`` → Readonly Form
    - Cơ chế ``readonly_domain`` trên ``th.tuition.ticket`` và ``res.partner`` để giới hạn sửa trường cho đúng người phụ trách.
  * - ``th_select_module``
    - ``th_srm`` ← Module chọn
    - Cung cấp sản phẩm ``th_refund_product`` dùng cho dòng hoàn tiền trong ``th.refund.invoice.srm``.
  * - ``th_fastapi_b2c`` (FastAPI endpoint)
    - ``th_srm`` ↔ B2C
    - **Models (th_fastapi_b2c):** ``th.tuition.ticket`` bổ sung ``th_is_sync_b2c``; ``write()`` hook trigger PUT lên B2C khi thay đổi các trường sync; ``unlink()`` hook trigger DELETE nếu ``th_is_sync_b2c = True``. ``th.tuition.period`` bổ sung ``action_sync_b2c_from_period()`` batch sync. ``th.student`` bổ sung ``write()`` hook — khi ``th_student_code``, ``th_class`` hoặc ``th_origin_id`` thay đổi → tìm phiếu đã đồng bộ → gọi ``update_ticket_b2c()``. **Router (FastAPI):** ``b2c_srm_router`` (app="e2_v1"): GET ``/v1/e2_v1/{item_id}``, GET ``/v1/e2_v1/student/{item_id}``, POST ``/v1/e2_v1/contacts`` (batch ≤100). ``tuition_ticket_router`` (app="b2c"): PUT/POST/DELETE ``/tuitionticket...``. **Auth:** API key + username header. Gọi logged via ``th.log.api`` with ``is_log_fast_api=True``. Chi tiết nghiệp vụ tại ``srm_business.rst`` Section 3.5.
  * - ``th_zns`` (Zalo Notification Service)
    - ``th_zns`` → ``th_srm``
    - Module độc lập quản lý Zalo OA. Module ``th_zns_interfer_srm`` làm cầu nối. Chiến dịch loại "Học phí" dùng recipient từ ``th.tuition.ticket`` đã sync B2C, chỉ hiện SV chưa nhận tin (tránh spam). Kết quả gửi đồng bộ ngược qua webhook ``/campaign_send_message_zns/final`` → trường ``th_state_message_zns`` ("-1"/"0"/"1"), ``th_sending_time``, ``th_receiving_time``, ``th_zns_campaign_id`` trên phiếu. Mẫu tin ZNS có workflow duyệt 6 bước. Chi tiết nghiệp vụ tại ``srm_business.rst`` Section 3.6.

7. Cấu trúc Source Code
====================================================================

.. code-block:: text

  th_srm/
  ├── __init__.py
  ├── __manifest__.py                       ← Khai báo module, version, dependencies, assets, data files
  ├── models/
  │   ├── __init__.py
  │   ├── student.py                        ← th.student, th.student.status, th.student.status.detail,
  │   │                                      th.study.result, th.student.profile (kế thừa)
  │   ├── tuition.py                        ← th.tuition.period, th.tuition.ticket,
  │   │                                      th.list.student.in.tuition.period
  │   ├── learning.py                       ← th.learning.period, th.learning.ticket,
  │   │                                      th.list.student.in.learning.period
  │   ├── srm_team.py                       ← th.srm.team (đội chăm sóc + round-robin)
  │   ├── configuration_srm.py              ← th.internship.conditions, th.exempted.subject,
  │   │                                      th.status.student.particular, th.fee.status.particular,
  │   │                                      th.care.schedule.of.defer, th.subject.registration.status
  │   │                                      th.status.category (kế thừa từ th_setup_parameters)
  │   ├── ballot_type.py                    ← th.ballot.type, th.ballot.status
  │   ├── subject.py                        ← th.subject (môn học)
  │   ├── university.py                      ← th.origin (kế thừa: action view lead SRM)
  │   ├── th_university_major.py            ← th.university.major (bổ sung th_subject Many2many)
  │   ├── status_detail.py                  ← th.student.status.detail (trùng định nghĩa, module thứ hai)
  │   ├── th_status_detail.py               ← th.status.detail (kế thừa từ th_setup_parameters)
  │   ├── res_partner.py                    ← res.partner (kế thừa: SRM leads, onchange name)
  │   ├── res_user.py                       ← res.users (bổ sung th_manager_of_user_ids)
  │   ├── srm_sale_order.py                 ← sale.order (kế thừa: SRM fields, refund action)
  │   ├── account_move.py                   ← account.move (kế thừa: SRM fields, sync payment)
  │   └── mail_message.py                    ← mail.message (kế thừa: auto lognote sync)
  ├── wizard/
  │   ├── __init__.py
  │   ├── tuition_period_wizard.py           ← th.tuition.period.wizard (import HP từ Excel)
  │   ├── srm_import_wizard.py              ← th.import.study.result (import kết quả học tập 1 SV)
  │   ├── srm_share_opportunities_wizard.py ← srm.assign.leads (chia cơ hội đội/cá nhân)
  │   ├── import_learning_results_wizard.py ← import.learning.results.wizard (import KQHT nhiều SV)
  │   ├── change_semester_wizard.py          ← th.change.semester.wizard
  │   ├── account_payment_register.py       ← account.payment.register (SRM override, hiện không dùng)
  │   ├── th_refund_invoice_srm.py          ← th.refund.invoice.srm (hoàn tiền HP)
  │   ├── change_status_student_wizard.py   ← th.change.status.student.wizard
  │   ├── check_interact_views_wizard.py  ← th.check.interact.wizard, th.check.all.interact.wizard (kế thừa)
  │   ├── th_check_exam_conditions_wizard.py ← th.check.exam.conditions.wizard (kiểm tra điều kiện thi)
  │   ├── change_fee_status.py              ← th.change.fee.status.wizard
  │   ├── change_quantity_wizard.py         ← th.change.quantity.wizard
  │   └── srm_temp_assignment.py            ← th.student.temp.assignment (phân công tạm thời)
  ├── views/
  │   ├── student.xml                       ← Form/Tree/Search view th.student chính
  │   ├── tuition.xml                       ← Form/Tree th.tuition.period, th.tuition.ticket, th.list.student.in.tuition.period
  │   ├── learning.xml                      ← Form/Tree th.learning.period, th.learning.ticket, th.list.student.in.learning.period
  │   ├── srm_team.xml                      ← Form view th.srm.team
  │   ├── configuration_srm.xml             ← Form/List các danh mục cấu hình SRM
  │   ├── status_detail.xml                 ← Form/List th.student.status, th.student.status.detail
  │   ├── subject.xml                       ← Form/List th.subject
  │   ├── ballot_type_view.xml              ← Form/List th.ballot.type, th.ballot.status
  │   ├── srm_sale_order.xml               ← Form view sale.order (SRM fields)
  │   ├── srm_invoice.xml                   ← Form view account.move (SRM fields)
  │   ├── srm_account_payment.xml           ← Form view account.payment (SRM fields)
  │   ├── res_partner.xml                   ← Form view res.partner (SRM leads section)
  │   ├── view_mail_message.xml             ← Tree view mail.message cho SRM lognote
  │   ├── university_view_kanban.xml        ← Kanban view th.origin (action SRM)
  │   ├── th_university_major.xml           ← Form th.university.major (th_subject field)
  │   └── menu.xml                          ← Khai báo hệ thống menu điều hướng SRM
  ├── security/
  │   ├── th_student_security.xml          ← Module category, groups, record rules
  │   └── ir.model.access.csv               ← ACL cho toàn bộ model SRM
  ├── data/
  │   ├── th_setup_data.xml                ← Activate module SRM trong th_setup_parameters
  │   └── ir_cron.xml                      ← Cron jobs: check expiration, revert temp assignment
  ├── migrations/
  │   └── 16.0.07032026/
  │       └── post-migrate.py              ← Migration: sinh UUID cho dữ liệu cũ, xử lý trùng lặp UUID
  ├── docs/
  │   ├── index.rst
  │   ├── srm_technical.rst                ← Tài liệu kỹ thuật (file này)
  │   ├── srm_business.rst                  ← Tài liệu nghiệp vụ
  │   ├── workflows.rst                     ← Mô tả workflow
  │   ├── security.rst                      ← Tài liệu bảo mật
  │   └── api.rst                           ← Tài liệu API tích hợp
  └── static/
      └── src/
          └── excel/                        ← File Excel mẫu: import HP, import HT, import KQHT

8. Lịch sử Thay đổi Kỹ thuật (Changelog)
====================================================================

.. list-table::
  :widths: 15 85
  :header-rows: 0

  * - Thời gian
    - Thay đổi
  * - 07/03/2026
    - Phiên bản hiện tại v16.0.07032026.
  * - 20/04/2026
    - Viết tài liệu kỹ thuật srm_technical.rst 
