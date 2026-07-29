.. _abs_attendances_module:

Module Dự án (th_project)
=====================

Tổng quan
---------

**Kế thừa module**:

- ``project``
- ``base``

**Mục tiêu**:

Module ``th_project`` được kế thừa và mở rộng các chức năng quản lý dự án trong module gốc ``project`` và có thêm chức năng quản lý deadline

Chức năng chỉnh sửa
------------------

1. Quản lý nhiệm vụ (project.task)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Model kế thừa**:
- ``project.task`` (từ module gốc ``project``)
**Mục đích kế thừa**:

- Kế thừa project.task để thêm mới các trường thông tin cần thiết và liên kết với bảng theo dõi deadline ``th.date.deadline.project``.


**View / Action / Menu**:

- **Views**:
  - ``project_task_view.xml``: Kế thừa formview để thêm các thông tin về deadline và kanbanview để chỉnh sửa giao diện cho phù hợp.


