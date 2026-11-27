/** @odoo-module **/

import { registerModel } from '@mail/model/model_core';
import { attr, one } from '@mail/model/model_field';

registerModel({
    name: 'ThCustomApproval',
    recordMethods: {
        /**
         * Duyệt th.custom.approval.approver hiện tại.
         */
        async approve() {
            const activity = this.activity;
            await this.messaging.rpc({
                model: 'th.custom.approval.approver',
                method: 'action_approve',
                args: [[this.id]],
            });
            if (activity.exists()) {
                activity.delete();
            }
            if (!this.exists()) {
                return;
            }
            this.delete();
        },
        /**
         * Từ chối th.custom.approval.approver hiện tại.
         */
        async refuse() {
            const activity = this.activity;
            await this.messaging.rpc({
                model: 'th.custom.approval.approver',
                method: 'action_refuse',
                args: [[this.id]],
            });
            if (activity.exists()) {
                activity.delete();
            }
            if (!this.exists()) {
                return;
            }
            this.delete();
        },
    },
    fields: {
        activity: one('Activity', {
            inverse: 'thCustomApproval',
        }),
        id: attr({
            identifying: true,
        }),
        isCurrentPartnerApprover: attr({
            default: false,
            related: 'activity.isCurrentPartnerAssignee',
        }),
        status: attr(),
    },
});
