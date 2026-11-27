/** @odoo-module */

import { registry } from "@web/core/registry"
import { SelectionField } from "@web/views/fields/selection/selection_field"
import { useState, useEffect } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
// import { useListener } from "@web/core/utils/hooks"

class DynamicSelectionField extends SelectionField {
    setup() {
        super.setup()
        // console.log("Selection Field Inherited");

        // Gọi ORM service
        this.orm = useService("orm");

        this.state = useState({
            options: [],
            th_oa_id: this.props.record.data.th_oa_id?.[0],
        });

        // cập nhật id khi record thay đổi
        useEffect(
            () => {
                this.state.th_oa_id = this.props.record.data.th_oa_id?.[0];
            },
            () => [this.props.record.data.th_oa_id?.[0]]
        );

        // khi id thay đổi => load selection
        useEffect(() => {
            let active = true;

            const change_selection_tag = async () => {
                const th_oa_id = this.state.th_oa_id;
                if (!th_oa_id) {
                    this.state.options = [];
                    return;
                }

                const result = await this.orm.read("th.zalo.account", [th_oa_id], ["th_tag"]);
                const th_tag_oa = result?.[0]?.th_tag;
                let newOptions = [];

                if (th_tag_oa === "1") {
                    newOptions = [["1", "Giao dịch"]];
                } else if (th_tag_oa === "2") {
                    newOptions = [
                        ["1", "Giao dịch"],
                        ["2", "Chăm sóc khách hàng"],
                    ];
                } else if (th_tag_oa === "3") {
                    newOptions = [
                        ["1", "Giao dịch"],
                        ["2", "Chăm sóc khách hàng"],
                        ["3", "Hậu mãi"],
                    ];
                }

                if (active) {
                    this.state.options = newOptions;
                }
            };

            change_selection_tag();

            return () => {
                active = false;
            };
        }, () => [this.state.th_oa_id]);
    }

    get options() {
        return this.state.options.length ? this.state.options : super.options;
    }

    get string() {
        if (this.props.type === "selection") {
            const option = this.options.find(o => o[0] === this.props.value);
            return option ? option[1] : "";
        }
        return super.string;
    }
}

DynamicSelectionField.supportedTypes = ["selection"];
registry.category("fields").add("dynamic_selection", DynamicSelectionField);
