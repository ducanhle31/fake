.. select module documentation master file, created by
   sphinx-quickstart on Mon Apr 28 14:12:11 2025.
   You can adapt this file completely to your liking, but it should at least
   contain the root `toctree` directive.


SELECT MODULE
==========

Tổng quan
---------

A. Mô tả module
~~~~~~~~~~~~~~~

Module dùng để kế thừa và customise các tính năng, logic của các model thuộc nghiệp vụ kế toán (account.move, sale.order,...) nhằm phục vụ cho logic chung của các module khối kinh doanh (CRM, APM, SRM).

B. Đối tượng sử dụng
~~~~~~~~~~~~~~~~~~~~

1. Phòng phát triển ERP (Trung tâm IT)

C. Phụ thuộc (các module liên quan)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

1. th_setup_parameters
2. th_base
3. th_finance
4. sale_management
5. account_accountant

.. toctree::
   :maxdepth: 2
   :caption: Chi tiết module:

   docs/workflows
   docs/api
   docs/security
