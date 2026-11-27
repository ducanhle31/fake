/** @odoo-module **/

import { registerPatch } from '@mail/model/model_core';
import { one } from '@mail/model/model_field';
import { clear } from '@mail/model/model_field_command';
// Đảm bảo model definition được tải trước khi patch
import '@mail/models/activity_list_view_item';

registerPatch({
    name: 'ActivityListViewItem',
    fields: {
        thCustomApprovalView: one('ThCustomApprovalView', {
            compute() {
                if (this.activity.thCustomApproval) {
                    return {};
                }
                return clear();
            },
            inverse: 'activityListViewItemOwner',
        }),
        hasEditButton: {
            compute() {
                if (this.thCustomApprovalView) {
                    return false;
                }
                return this._super();
            }
        },
        hasMarkDoneButton: {
            compute() {
                if (this.thCustomApprovalView) {
                    return false;
                }
                return this._super();
            },
        },
    }
});
