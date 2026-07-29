from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class PullRequest(models.Model):
    _name = 'th.project.pull.request'
    _description = 'Pull Request của dự án'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'th_id_pr_int'
    _sql_constraints = [('pr_unique_name','UNIQUE(name)','Tên bản ghi đã tồn tại'),
                        ('pr_unique_linkpr','UNIQUE(th_link_pr)','Link Pull request đã tồn tại')]


    name = fields.Char('Tên', readonly=True, help="Tên hiển thị của pull request, sẽ được tự động sinh từ tên nhiệm vụ")
    th_description = fields.Html('Mô tả', tracking=True, help="Mô tả nội dung chi tiết của pull request")
    th_tags_ids = fields.Many2many('th.project.tags', string='Thẻ tags', required=True, tracking=True, help="Gán các thẻ")
    th_link_pr = fields.Char('Link pull request', help="Link phải có dạng 'https://_/pull/_id'", tracking=True)
    th_id_pr_int = fields.Integer('ID Pull Request', compute='_compute_th_id_pr', store=True, help='id dưới dạng int để dễ dàng khi sắp xệp theo thứ tự')
    th_id_pull_request = fields.Char('ID Pull Request', compute='_compute_th_id_pr', store=True, help='id pull request được tính từ khi nhập link pull request hợp lệ')
    state = fields.Selection([('samdev', 'Samdev'),
                              ('uat', 'UAT'),
                              ('staging', 'Staging'),
                              ('product', 'Production')
                              ], 'Trạng thái', default='samdev',readonly=True, tracking=True, help='Trạng thái')

    th_person_create_id = fields.Many2one('res.users', string='Người tạo', default=lambda self: self.env.user, tracking=True, help="Người tạo pull request")
    th_task_id = fields.Many2one('th.project.task', 'Nhiệm vụ', required=True, tracking=True, help="Nhiệm vụ liên quan đến pull request này")

    # lấy Id Pull Request khi nhập link
    @api.depends('th_link_pr')
    def _compute_th_id_pr(self):
        for pull in self:
            if pull.th_link_pr:
                if "pull/" in pull.th_link_pr:
                    id_pullrequest = pull.th_link_pr.split('/')[-1]
                    try:
                        pull.th_id_pr_int = int(id_pullrequest)
                        pull.th_id_pull_request = id_pullrequest
                    except:
                        raise ValidationError('Pull Request Link không hợp lệ, id cuối phải là số')

                else:
                    raise ValidationError(
                        'Pull Request Link không hợp lệ vd (https://github.com/aumcntt/sambala/pull/1234)')

            else:
                pull.th_id_pr_int = False
                pull.th_id_pull_request = False

    # Button mở form pull request trên tree view
    def th_open_pull_request_form(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Pull Request',
            'view_mode': 'form',
            'res_model': 'th.project.pull.request',
            'res_id': self.id,
            'target': 'current',
        }

    # Smart button mở nhiệm vụ gán với pull request này
    def th_action_open_task(self):
        self.ensure_one()
        if not self.th_task_id:
            raise UserError("Không có nhiệm vụ nào được liên kết với pull request này.")

        return {
            'type': 'ir.actions.act_window',
            'name': 'Nhiệm vụ',
            'res_model': 'th.project.task',
            'res_id': self.th_task_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    # Smart button mở kế hoạch
    def th_action_open_plan(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Kế hoạch',
            'res_model': 'th.project.update.plan',
            'domain': [('th_task_ids', 'in', [self.th_task_id.id])],
            'view_mode': 'tree,form',
            'target': 'current',
        }

    @api.model
    def create(self, vals):
        if not vals.get('name') and vals.get('th_task_id'):
            task = self.env['th.project.task'].browse(vals['th_task_id'])

            record = super().create(vals)
            record.name = f"PR #{record.id} - {task.name}"
            return record
        return super().create(vals)

    def write(self, vals):
        res = super().write(vals)
        for record in self:
            if not record.name and record.th_task_id:
                record.name = f"PR #{record.id} - {record.th_task_id.name}"
        return res
