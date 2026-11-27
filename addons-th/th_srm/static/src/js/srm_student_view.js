/** @odoo-module **/

import {registry} from '@web/core/registry';
import {listView} from '@web/views/list/list_view';
import {ListController} from '@web/views/list/list_controller';
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import rpc from 'web.rpc';

export class SrmListController extends ListController {
    async setup() {
        super.setup()
        this.archiveEnabled = false;
        // this.isManager = await this.model.user.hasGroup("th_prm.group_prm_administrator");
    }

    async onClickSettingDomainLead() {
        const activeIds = await this.getSelectedResIds()
        let userCompletedAction = false

        if (activeIds.length !== 0) {
            try {
                await this.actionService.doAction({
                    name: 'Chia cơ hội',
                    res_model: 'srm.assign.leads',
                    views: [[false, 'form']],
                    type: 'ir.actions.act_window',
                    target: 'new',
                    view_mode: 'form',
                    context: {'active_ids': activeIds, 'active_model': 'th.student'},
                });

                // Thiết lập sự kiện cho nút lưu trong popup
                $('.save-button-in-popup').on('click', async () => {
                    userCompletedAction = true;

                    if (userCompletedAction) {
                        try {
                            const result = await rpc.query({
                                model: 'th.student',
                                method: 'write',
                                args: [activeIds, {th_semester: '0'}],
                            });
                            userCompletedAction = false; // Reset biến sau khi hoàn thành
                        } catch (error) {
                            console.error('Lỗi khi cập nhật dữ liệu:', error);
                        }
                    } else {
                        console.log('Người dùng chưa hoàn thành hành động trong popup');
                    }
                });
            } catch (error) {
                console.error('Lỗi khi mở popup "Chia cơ hội":', error);
            }
        } else {
            this.dialogService.add(ConfirmationDialog, {
                title: "Thông báo!",
                body: "Bạn phải chọn ít nhất 1 cơ hội để thực hiện hành động này!",
                confirm: () => {},
            });
        }
    }
}

export const srmListView = {
    ...listView,
    Controller: SrmListController,
    buttonTemplate: "th_srm.SrmStudentView.Buttons",
}

registry.category('views').add('srm_lead_list', srmListView);