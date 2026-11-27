from odoo import models
from odoo.tools.misc import split_every

class QueueBatchMixin(models.AbstractModel):
    _name = 'queue.batch.mixin'
    _description = 'Hỗ trợ chia nhỏ recordset để gọi with_delay theo batch'

    def with_delay_batch(self, method_name, record_ids=None, batch_size=100, delay_kwargs=None, *args, **kwargs):
        """
        Gọi hàm `method_name` theo từng batch bằng queue job.

        - record_ids: danh sách ID hoặc tuple recordset (mặc định = self.ids)
        - batch_size: số bản ghi mỗi job
        - delay_kwargs: tham số truyền thêm cho with_delay()
        - args/kwargs: tham số truyền cho method

        Trả về: danh sách job đã tạo.

        Cách sử dụng:
        B1: Kế thừa 'queue.batch.mixin' vào model cần sử dụng
        B2: Gọi hàm sử dụng self.with_delay_batch("action_create_sale_order", tuition_ids, batch_size=50)
        """
        delay_kwargs = delay_kwargs or {}
        record_ids = record_ids or self.ids
        jobs = []

        for ids_chunk in split_every(batch_size, record_ids):
            records = ids_chunk[0].browse([r.id for r in ids_chunk])
            # Chỉ truyền list of IDs
            job = getattr(self.with_delay(**delay_kwargs), method_name)(records, *args, **kwargs)
            jobs.append(job)

        return jobs
