/** @odoo-module **/

import { registry } from '@web/core/registry';
import { listView } from '@web/views/list/list_view';
import { ListController } from '@web/views/list/list_controller';
import { useService } from "@web/core/utils/hooks";
const { onWillStart, useComponent } = owl;
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { _t } from "web.core";
import rpc from 'web.rpc';

// Hàm mở wizard tìm DS mã cơ hội/ mã khách hàng
async function openMultiCodeWizard(controller, actionService) {
    // Lấy danh sách domain
    const currentDomain =
        controller.model?.root?.domain ||
        controller.props?.domain ||
        [];
        
    // Truyền domain vào context để phục vụ tìm kiếm
    await actionService.doAction("th_crm.action_crm_lead_multi_code_wizard", {
        additionalContext: {
            ...controller.props.context,
            domain_for_lead_multi_code: currentDomain,
        },
    });
}

export class CrmListController extends ListController {
    setup(){
        super.setup()
        const component = useComponent();
        const user = useService("user");
        const action = useService("action");
        this.archiveEnabled = false;

        onWillStart(async () => {
            component.isSalesManager = await user.hasGroup("sales_team.group_sale_manager");
            component.hideMultiCodeButton = this.props.context?.hide_multi_code_button;
        });
        component.archiveActiveIds = async (active_ids) =>{
             await rpc.query({
                model: 'crm.lead',
                method: 'th_action_archive',
                args: [active_ids],
            });
            this.model.load();
        };
        component.onClickSettingDomainLead = async () => {
            const activeIds = await this.getSelectedResIds()
            let hasEmptyPhone = false;

            if (activeIds.length !== 0) {
                  for (const id of activeIds) {
                    const phone = await rpc.query({
                        model: 'crm.lead',
                        method: 'read',
                        args: [[id], ['phone']],
                    }).then((result) => result[0].phone);

                    if (!phone) {
                        hasEmptyPhone = true;
                        break;
                    }
                }

                if (hasEmptyPhone) {
                    this.dialogService.add(ConfirmationDialog, {
                        title: "Thông báo!",
                        body: "Trường 'Điện thoại' không được bỏ trống khi Thu hồi về kho.",
                        confirm: async () => {
                        },
                    });
                    return;
                }

                this.dialogService.add(ConfirmationDialog, {
                    title: "Xác nhận thu hồi",
                    body: "Bạn có chắc chắn muốn thu hồi về kho",
                    confirm: async () => await this.archiveActiveIds(activeIds),
                    cancel: () => {},
                });
            }
            else
            {
                this.dialogService.add(ConfirmationDialog, {
                    title: "Cảnh báo!",
                    body: "Bạn phải lựa chọn ít nhất 1 cơ hội cần thu hồi về kho!",
                    confirm: async () => {},
                });
            }
            // {
            //     action.doAction({
            //         name: "Điều kiện thu hồi",
            //         type: "ir.actions.act_window",
            //         res_model: "crm.lead.reuse",
            //         target: "new",
            //         views: [[false, "form"]],
            //         context: {'storage': true, 'default_th_storage': true, 'university': this.props.context.active_id},
            //     });}
        };
        component.onClickOpenMultiCodeWizard = async () => {
            await openMultiCodeWizard(this, action);
        };
    }
};
CrmListController.template = "th_crm.CrmOpportunityListView";

export const crmListView = {
    ...listView,
    Controller: CrmListController,
}
export class CrmListReuseController extends ListController {
    setup(){
        super.setup()
        const component = useComponent();
        const user = useService("user");
        const action = useService("action");
        this.archiveEnabled = false;

        onWillStart(async () => {
            component.isSalesManager = await user.hasGroup("sales_team.group_sale_manager");
            component.isAdminCRM = await user.hasGroup("th_crm.th_group_admin_crm");
            component.isArchive = !!this.props.context?.archives;
            component.hideMultiCodeButton = this.props.context?.hide_multi_code_button;
        });
        component.onClickReuseOpportunity = async () => {
            const activeIds = await this.getSelectedResIds()
            let hasEmptyPhone = false;

            if (activeIds.length !== 0) {
                for (const id of activeIds) {
                    const phone = await rpc.query({
                        model: 'crm.lead',
                        method: 'read',
                        args: [[id], ['phone']],
                    }).then((result) => result[0].phone);

                    if (!phone) {
                        hasEmptyPhone = true;
                        break;
                    }
                }

                if (hasEmptyPhone) {
                    this.dialogService.add(ConfirmationDialog, {
                        title: "Thông báo!",
                        body: "Trường 'Điện thoại' không được bỏ trống khi Tái sử dụng.",
                        confirm: async () => {
                        },
                    });
                    return;
                }

                this.actionService.doAction({
                    name: _t('Tái sử dụng'),
                    res_model: 'crm.lead.reuse',
                    views: [[false, 'form']],
                    type: 'ir.actions.act_window',
                    target: 'new',
                    view_mode: 'form',
                    context: {'default_th_create_reuse': true,
                                'reuse_ccs': true,
                              'active_ids': activeIds,},
                    });
                // this.dialogService.add(ConfirmationDialog, {
                //     title: "Tái sử dụng",
                //     body: "Bạn có chắc chắn muốn tái sử dụng cơ hội?",
                //     confirm: async () => {
                //         // await this.dialogService.add(ConfirmationDialog, {
                //         // title: "Tái sử dụng",
                //         // body: "Bạn có chắc chắn muốn tái sử dụng cơ hội?",
                //         //         confirm: async () => {},
                //         //         cancel: () => {},
                //         //     });
                //
                //         // await rpc.query({
                //         //     model: 'crm.lead',
                //         //     method: 'th_create_ccs_lead',
                //         //     args: [[], activeIds],
                //         // });
                //         // return this.actionService.doAction({
                //         //     'type': 'ir.actions.client',
                //         //     'tag': 'reload',
                //         // });
                //     },
                //     cancel: () => {
                //     },
                // });
            }
            else
                {
                this.dialogService.add(ConfirmationDialog, {
                    title: "Cảnh báo!",
                    body: "Bạn phải lựa chọn ít nhất 1 cơ hội muốn tái sử dụng!",
                    confirm: async () => {},
                });
            }
            // {
            //     action.doAction({
            //         name: "Điều kiện lọc cơ hội",
            //         type: "ir.actions.act_window",
            //         res_model: "crm.lead.reuse",
            //         target: "new",
            //         views: [[false, "form"]],
            //         context: {'storage': false, 'default_th_storage': false},
            //     });
            // }
        };

        component.onClickCreateLead = async () => {
            this.actionService.doAction({
                name: _t('Mới'),
                res_model: 'crm.lead',
                views: [[false, 'form']],
                type: 'ir.actions.act_window',
                target: 'current',
                view_mode: 'form',
                context: {},
            });
        };

        component.onClickOpenMultiCodeWizard = async () => {
            await openMultiCodeWizard(this, action);
        };
    }

    getActionMenuItems() {
        const actionMenus = super.getActionMenuItems();
        // console.log("========================");
        // console.log(this.isArchive);
        // console.log(this.isAdminCRM);
        
        // Ẩn "Chia cơ hội" trong Kho cơ hội, chỉ có quyền Admin mới được xem
        if (this.isArchive && !this.isAdminCRM) {
            // console.log('DEBUG actionMenus before filter', actionMenus);

            // Hàm kiểm tra 1 item menu có phải là action "Chia cơ hội" hay không
            const noAction = (item) => {
                const label = ((item.description || item.action?.name || item.name || '') + '').toString().trim().toLowerCase();
                return (
                    label.includes('chia cơ hội')
                );
            };

            // Xử lý nhóm menu "other" nếu có
            if (actionMenus.other) {
                actionMenus.other = actionMenus.other.filter((item) => {
                    // Kiểm tra item này có phải action cần ẩn không
                    const hide = noAction(item);
                    // if (hide) console.log('Hiding other action menu item:', item);

                    // filter giữ lại những item KHÔNG bị ẩn
                    return !hide;
                });
            }

            // Xử lý nhóm menu "action" nếu có
            if (actionMenus.action) {
                actionMenus.action = actionMenus.action.filter((item) => {
                    // Kiểm tra item này có phải action cần ẩn không
                    const hide = noAction(item);
                    // if (hide) console.log('Hiding action menu item:', item);

                    // filter giữ lại những item KHÔNG bị ẩn
                    return !hide;
                });
            }
            // console.log('DEBUG actionMenus after filter', actionMenus);
        }
        return actionMenus;
    }
};
CrmListReuseController.template = "th_crm.CrmOpportunityListReuseView";

export const crmListReuseView = {
    ...listView,
    Controller: CrmListReuseController,
}
registry.category('views').add('crm_lead_list', crmListView);
registry.category('views').add('crm_lead_list_reuse', crmListReuseView);