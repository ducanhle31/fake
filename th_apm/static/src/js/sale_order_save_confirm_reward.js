/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { ListRenderer } from "@web/views/list/list_renderer";

const WARNING_MSG = "Ưu đãi có thể bị mất";

/**
 * Bắt sự kiện bấm thùng rác trong list (order_line one2many)
 * Nếu là sale.order.line & is_reward_line => confirm
 */
patch(ListRenderer.prototype, "th_apm.confirm_reward_delete_on_trash", {
    setup() {
        this._super(...arguments);
        this.dialogService = useService("dialog");
    },

    async onDeleteRecord(record) {
        const superDelete = this._super.bind(this);
        const resModel = record?.resModel;
        const isReward = !!record?.data?.is_reward_line;

        // chỉ áp cho reward line của sale.order.line
        if (resModel === "sale.order.line" && isReward) {
            return await new Promise((resolve, reject) => {
                this.dialogService.add(ConfirmationDialog, {
                    title: "Cảnh báo",
                    body: WARNING_MSG,
                    confirmLabel: "Vẫn xóa",
                    cancelLabel: "Hủy",
                    confirm: async () => {
                        try {
                            await superDelete(record);
                            resolve(true);
                        } catch (e) {
                            reject(e);
                        }
                    },
                    cancel: () => resolve(false),
                });
            });
        }

        return await superDelete(record);
    },
});

