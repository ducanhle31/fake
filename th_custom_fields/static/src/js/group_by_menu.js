/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { GroupByMenu } from "@web/search/group_by_menu/group_by_menu";
import rpc from 'web.rpc';
const { onWillStart } = owl;

patch(GroupByMenu.prototype, 'th_custom_fields.group_by_menu', {
    setup() {
        this._super();
        onWillStart(this.onWillStart);
    },

    async onWillStart(){
        const fields_name = await rpc.query({
            model: "custom.groupby.fields",
            method: "get_fields_name",
            args: [[], this.env.searchModel.resModel]
        });
        if (fields_name.length) {
            this.fields = this.fields.filter((field) => fields_name.includes(field.name));
        }
    },
});