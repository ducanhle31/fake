==============
Endpoint
==============

A. APM
============================
1. Tạo cơ hội APM bên B2B
--------------------------------------
1. Phương thức
    * Post

2. URL
    * /api/apmleads/{id_b2b}

3. Hàm
    * create_apm_lead

4. Chức năng
    * Đồng bộ tạo cơ hội APM từ Sambala sang B2B

2. Xóa cơ hội APM bên B2B
--------------------------------------
1. Phương thức
    * Delete

2. URL
    * /api/apmleads/{id_b2b}

3. Hàm
    * delete_apm_lead

4. Chức năng
    * Đồng bộ xóa cơ hội APM từ Sambala sang B2B

3. Tạo đặc điểm APM sang B2B
--------------------------------------
1. Phương thức
    * Post

2. URL
    * /api/thapmtrait/{id_b2b}

3. Hàm
    * create_apm_trait

4. Chức năng
    * Đồng bộ tạo đặc điểm APM từ Sambala sang B2B

B. CRM
============================
1. Tạo cơ hội CRM bên B2B
--------------------------------------
1. Phương thức
    * Post

2. URL
    * /api/crmlead/{id_b2b}

3. Hàm
    * call_crm_lead
    * update_data_crm

4. Chức năng
    * Đồng bộ tạo cơ hội CRM từ Sambala sang B2B

2. Xóa cơ hội CRM bên B2B
--------------------------------------
1. Phương thức
    * Delete

2. URL
    * /api/crmlead/{id_b2b}

3. Hàm
    * delete_crm_lead

4. Chức năng
    * Đồng bộ xóa cơ hội CRM từ Sambala sang B2B

3. Đồng bộ cơ hội CRM bên B2B
--------------------------------------
1. Phương thức
    * Post

2. URL
    * /api/updatecrm

3. Hàm
    * sync_crm
    * update_data_crm

4. Chức năng
    * Đồng bộ thông tin cơ hội CRM từ Sambala sang B2B

4. Tạo log note bên B2B
--------------------------------------
1. Phương thức
    * Post

2. URL
    * /api/mailmessages/{id_b2b}

3. Hàm
    * create_mail_messages
    * create_mail_message

4. Chức năng
    * Đồng bộ tạo log note từ Sambala sang B2B

5. Xóa log note bên B2B
--------------------------------------
1. Phương thức
    * Delete

2. URL
    * /api/mailmessage/{id}

3. Hàm
    * delete_mail_message

4. Chức năng
    * Đồng bộ xóa log note từ Sambala sang B2B

6. Tạo lịch sử chăm sóc bên B2B
--------------------------------------
1. Phương thức
    * Post

2. URL
    * /api/carehistory/{id_crm_b2b}

3. Hàm
    * create_th_care_history

4. Chức năng
    * Đồng bộ tạo lịch sử chăm sóc từ Sambala sang B2B

7. Tạo thông báo cơ hội trùng bên B2B
--------------------------------------
1. Phương thức
    * Post

2. URL
    * /api/duplicateleadnotify/

3. Hàm
    * create_duplicate_lead_notify

4. Chức năng
    * Đồng bộ tạo thông báo cơ hội trùng từ Sambala sang B2B

8. Đồng bộ bảng Map ID bên B2B
--------------------------------------
1. Phương thức
    * Post

2. URL
    * /api/mappingidcrmstage/

3. Hàm
    * mapping_id_crm_stage

4. Chức năng
    * Đồng bộ tạo bản ghi bảng Map ID từ Sambala sang B2B

9. Đồng bộ liên hệ bên B2B
--------------------------------------
1. Phương thức
    * Post

2. URL
    * /api/contact/{id_b2b}

3. Hàm
    * call_contact
    * update_contact

4. Chức năng
    * Đồng bộ thông tin liên hệ từ Sambala sang B2B

C. SRM
============================
1. Lấy thông tin sinh viên SRM bên B2C
--------------------------------------
1. Phương thức
    * Get

2. URL
    * /{item_id}

3. Hàm
    * get_partners

4. Chức năng
    * Lấy thông tin sinh viên từ B2C
