from odoo import fields, models, api, tools
import logging
from markupsafe import escape as html_escape

class ThCheckAllInteractWizard(models.TransientModel):
    _name = "th.check.all.interact.wizard"
    _description = "Kiểm tra tương tác của nhân sự"

    th_user_id = fields.Many2one('res.users', string='Nhân sự')
    th_start_date = fields.Date('Ngày Bắt Đầu')
    th_end_date = fields.Date('Ngày Kết Thúc')
    th_message_ids = fields.One2many(comodel_name="th.all.message.wizard", inverse_name="th_check_interact_id", string="Lịch sử")
    th_number_of_interactive = fields.Integer('Số lượng tương tác')
    th_module = fields.Selection(string="Module", selection=[('crm', 'CRM'), ('srm', 'SRM'), ('apm', 'APM')], default='crm')

class ThAllMessageWizard(models.TransientModel):
    _name = "th.all.message.wizard"
    _description = "Lịch sử "

    name = fields.Char(string="Cơ hội")
    th_description = fields.Char(string="Mô tả")
    th_check_interact_id = fields.Many2one(comodel_name="th.check.all.interact.wizard")
    th_date = fields.Datetime('Ngày')
    th_lognote_creator = fields.Many2one('res.users', string='Người Lognote')

    @api.model_create_multi
    def create(self, vals_list):
        # Add code here
        return super(ThAllMessageWizard, self).create(vals_list)


_logger = logging.getLogger(__name__)

class ThStaffInteractLog(models.Model):
    """Read model phục vụ tính năng Check năng suất nhân sự.

    Không thay thế mail.message nghiệp vụ gốc. Model này chỉ mirror các lognote/comment
    cần đo năng suất từ 3 module lớn: CRM, APM, SRM.
    """

    _name = "th.staff.interact.log"
    _description = "Log tương tác nhân sự"
    _order = "date desc, id desc"
    _rec_name = "record_name"

    mail_message_id = fields.Many2one("mail.message", string="Lognote gốc", required=True,
                                      index=True, ondelete="cascade", copy=False)
    module = fields.Selection([
        ("crm", "CRM"),
        ("apm", "APM"),
        ("srm", "SRM")], string="Module", required=True, index=True)
    message_type = fields.Selection([
            ("email", "Email"),
            ("comment", "Comment"),
            ("notification", "System notification"),
            ("user_notification", "User specific notification"),
        ], string="Loại tin", default="comment", index=True)
    model = fields.Char(string="Model", required=True, index=True)
    res_id = fields.Integer(string="ID bản ghi", required=True, index=True)
    record_name = fields.Char(string="Bản ghi", index=True)
    target_display_url = fields.Html(string="Bản ghi", compute="_compute_target_display_url", sanitize=False)

    body = fields.Html(string="Nội dung", sanitize=False)
    body_text = fields.Text(string="Nội dung text")
    date = fields.Datetime(string="Ngày lognote", index=True)

    user_id = fields.Many2one("res.users", string="Nhân sự lognote", required=True, index=True)
    author_id = fields.Many2one("res.partner", string="Tác giả", index=True)

    _sql_constraints = [
        (
            "mail_message_unique",
            "unique(mail_message_id)",
            "Mỗi mail.message chỉ được mirror một lần vào log tương tác nhân sự.",
        )
    ]

    # def init(self):
    #     if not tools.table_exists(self._cr, self._table):
    #         return
    #     tools.create_index(
    #         self._cr,
    #         "th_staff_interact_log_model_user_date_idx",
    #         self._table,
    #         ["model", "user_id", "date"],
    #     )
    #     tools.create_index(
    #         self._cr,
    #         "th_staff_interact_log_module_user_date_idx",
    #         self._table,
    #         ["module", "user_id", "date"],
    #     )
    #     tools.create_index(
    #         self._cr,
    #         "th_staff_interact_log_model_res_id_idx",
    #         self._table,
    #         ["model", "res_id"],
    #     )

    @api.depends("model", "res_id", "record_name")
    def _compute_target_display_url(self):
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
        for rec in self:
            if rec.model and rec.res_id:
                name = html_escape(rec.record_name or f"{rec.model},{rec.res_id}")
                url = f"{base_url}/web#id={rec.res_id}&model={rec.model}&view_type=form"
                rec.target_display_url = f'<a href="{url}" target="_blank">{name}</a>'
            else:
                rec.target_display_url = ""

    @api.model
    def _target_model_to_module(self):
        return {
            "crm.lead": "crm",
            "th.apm": "apm",
            "th.student": "srm",
        }

    @api.model
    def _is_target_mail_message(self, message):
        return bool(
            message
            and message.message_type == "comment"
            and message.model in self._target_model_to_module()
            and message.res_id
        )

    @api.model
    def _get_target_record_name(self, model, res_id):
        if not model or not res_id or model not in self.env:
            return ""
        target = self.env[model].sudo().browse(res_id).exists()
        return target.display_name if target else ""

    @api.model
    def _prepare_from_mail_message(self, message):
        if not self._is_target_mail_message(message):
            return False

        body = message.body or ""
        record_name = getattr(message, "record_name", False) or self._get_target_record_name(
            message.model, message.res_id
        )

        return {
            "mail_message_id": message.id,
            "module": self._target_model_to_module()[message.model],
            "message_type": message.message_type,
            "model": message.model,
            "res_id": message.res_id,
            "record_name": record_name,
            "body": body,
            "body_text": tools.html2plaintext(body or ""),
            "date": message.date or message.create_date,
            "user_id": message.create_uid.id,
            "author_id": message.author_id.id,
        }

    @api.model
    def create_from_mail_messages(self, messages):
        """Mirror nhiều mail.message sang th.staff.interact.log.

        Dùng sudo khi gọi để không phụ thuộc quyền create của người dùng cuối.
        Người tạo lognote thật được lưu ở user_id, không dùng create_uid của bảng mới.
        """
        if not messages:
            return self.browse()

        messages = messages.sudo()
        existing_message_ids = set(
            self.sudo()
            .search([("mail_message_id", "in", messages.ids)])
            .mapped("mail_message_id")
            .ids
        )

        vals_list = []
        for message in messages:
            if message.id in existing_message_ids:
                continue
            vals = self._prepare_from_mail_message(message)
            if vals:
                vals_list.append(vals)

        return self.sudo().create(vals_list) if vals_list else self.browse()

    @api.model
    def cron_backfill_from_mail_message(self, limit=3000):
        ICP = self.env["ir.config_parameter"].sudo()
        cr = self.env.cr

        last_id = int(
            ICP.get_param(
                "th_staff_interact_log.backfill_last_mail_message_id",
                default="0",
            )
        )
        cutoff_id = int(
            ICP.get_param(
                "th_staff_interact_log.backfill_cutoff_mail_message_id",
                default="0",
            )
        )
        # Lần đầu chạy thì chốt mốc dữ liệu cũ cần xử lý
        if not cutoff_id:
            cr.execute("""
                    SELECT COALESCE(MAX(id), 0)
                    FROM mail_message
                    WHERE message_type = 'comment'
                        AND model IN ('crm.lead', 'th.apm', 'th.student')
                        AND res_id IS NOT NULL
                        AND res_id != 0
                """)
            cutoff_id = cr.fetchone()[0] or 0
            ICP.set_param(
                "th_staff_interact_log.backfill_cutoff_mail_message_id",
                str(cutoff_id),
            )
            _logger.info(
                "Khởi tạo cutoff_id backfill th.staff.interact.log: %s",
                cutoff_id,
            )

        cr.execute("""
                WITH batch AS (
                    SELECT m.id
                    FROM mail_message m
                    WHERE m.id > %s
                        AND m.id <= %s
                        AND m.message_type = 'comment'
                        AND m.model IN ('crm.lead', 'th.apm', 'th.student')
                        AND m.res_id IS NOT NULL
                        AND m.res_id != 0
                    ORDER BY m.id ASC
                    LIMIT %s
                ),
                author_user AS (
                    SELECT partner_id, MIN(id) AS user_id
                    FROM res_users
                    WHERE partner_id IS NOT NULL
                    GROUP BY partner_id
                ),
                inserted AS (
                    INSERT INTO th_staff_interact_log (
                        create_uid,
                        create_date,
                        write_uid,
                        write_date,
                        mail_message_id,
                        module,
                        message_type,
                        model,
                        res_id,
                        record_name,
                        body,
                        body_text,
                        date,
                        user_id,
                        author_id
                    )
                    SELECT
                        %s AS create_uid,
                        NOW() AS create_date,
                        %s AS write_uid,
                        NOW() AS write_date,
                        m.id AS mail_message_id,
                        CASE
                            WHEN m.model = 'crm.lead' THEN 'crm'
                            WHEN m.model = 'th.apm' THEN 'apm'
                            WHEN m.model = 'th.student' THEN 'srm'
                        END AS module,
                        m.message_type,
                        m.model,
                        m.res_id,
                        COALESCE(m.record_name, CONCAT(m.model, ',', m.res_id)) AS record_name,
                        m.body,
                        REGEXP_REPLACE(
                            REGEXP_REPLACE(COALESCE(m.body, ''), '<[^>]+>', ' ', 'g'),
                            '\\s+',
                            ' ',
                            'g'
                        ) AS body_text,
                        COALESCE(m.date, m.create_date, NOW()) AS date,
                        COALESCE(au.user_id, m.create_uid, %s) AS user_id,
                        m.author_id
                    FROM mail_message m
                    JOIN batch b ON b.id = m.id
                    LEFT JOIN author_user au ON au.partner_id = m.author_id
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM th_staff_interact_log l
                        WHERE l.mail_message_id = m.id
                    )
                    ON CONFLICT (mail_message_id) DO NOTHING
                    RETURNING id
                )
                SELECT
                    COALESCE((SELECT MAX(id) FROM batch), %s) AS max_mail_message_id,
                    (SELECT COUNT(*) FROM batch) AS processed_count,
                    (SELECT COUNT(*) FROM inserted) AS inserted_count
            """, (
            last_id,
            cutoff_id,
            limit,
            self.env.uid,
            self.env.uid,
            self.env.uid,
            last_id,
        ))

        max_mail_message_id, processed_count, inserted_count = cr.fetchone()

        if processed_count:
            ICP.set_param(
                "th_staff_interact_log.backfill_last_mail_message_id",
                str(max_mail_message_id),
            )

            _logger.info(
                "Backfill th.staff.interact.log: processed=%s, inserted=%s, last_id=%s, cutoff_id=%s",
                processed_count,
                inserted_count,
                max_mail_message_id,
                cutoff_id,
            )
        else:
            _logger.info(
                "Backfill th.staff.interact.log hoàn tất. last_id=%s, cutoff_id=%s",
                last_id,
                cutoff_id,
            )
            self._disable_backfill_cron()

        return True

    @api.model
    def _disable_backfill_cron(self):
        cron = self.env.ref(
            "th_setup_parameters.ir_cron_backfill_staff_interact_log",
            raise_if_not_found=False,
        )
        if cron:
            cron.sudo().write({"active": False})
            _logger.info("Đã tắt cron Backfill Staff Interact Log.")


class MailMessage(models.Model):
    _inherit = "mail.message"

    @api.model_create_multi
    def create(self, vals_list):
        messages = super().create(vals_list)
        self.env["th.staff.interact.log"].sudo().create_from_mail_messages(messages)
        return messages

    def write(self, vals):
        res = super().write(vals)
        sync_fields = {"body", "date", "message_type", "model", "res_id", "author_id"}
        if sync_fields.intersection(vals):
            log_model = self.env["th.staff.interact.log"].sudo()
            for message in self.sudo():
                log = log_model.search([("mail_message_id", "=", message.id)], limit=1)
                new_vals = log_model._prepare_from_mail_message(message)
                if new_vals:
                    new_vals.pop("mail_message_id", None)
                    if log:
                        log.write(new_vals)
                    else:
                        log_model.create(new_vals)
                elif log:
                    log.unlink()
        return res

