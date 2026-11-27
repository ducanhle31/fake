/** @odoo-module **/

import { registerPatch } from '@mail/model/model_core';
import { one } from '@mail/model/model_field';
import { clear, insert } from '@mail/model/model_field_command';

registerPatch({
    name: 'Activity',
    modelMethods: {
        /**
         * @override
         */
        convertData(data) {
            const data2 = this._super(data);
            if ('approver_id' in data && 'approver_status' in data) {
                if (!data.approver_id) {
                    data2.thCustomApproval = clear();
                } else {
                    data2.thCustomApproval = [
                        insert({ id: data.approver_id, status: data.approver_status }),
                    ];
                }
            }
            return data2;
        },
    },
    fields: {
        thCustomApproval: one('ThCustomApproval', {
            inverse: 'activity',
        }),
    },
});
