/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { CustomFilterItem } from "@web/search/filter_menu/custom_filter_item";
import rpc from 'web.rpc';
const { onWillStart } = owl;

patch(CustomFilterItem.prototype, 'th_custom_fields.custom_filter_item', {
    setup() {
        this._super();
        onWillStart(this.onWillStart);
    },

    async onWillStart(){
        const fields_name = await rpc.query({
            model: "custom.filter.fields",
            method: "get_fields_name",
            args: [[], this.env.searchModel.resModel]
        });
        if (fields_name.length) {
            this.fields = this.fields.filter((field) => fields_name.includes(field.name));
            this.conditions.pop();
            this.addNewCondition();
        }
    },
});