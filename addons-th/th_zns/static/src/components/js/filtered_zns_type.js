/** @odoo-module **/

import { registry } from "@web/core/registry";
import { SelectionField } from "@web/views/fields/selection/selection_field";
import { onWillStart, onWillUpdateProps } from "@odoo/owl";

export class FilteredSelectionField extends SelectionField {
    // Chỉ hiển thị loại mẫu là Tùy chỉnh và Thanh toán
    setup() {
        super.setup();
        this._filteredOnce = false;

        const applyFilter = () => {
            if (this._filteredOnce) return;
            const fieldInfo = this.props.record.fields[this.props.name];
            if (fieldInfo?.selection?.length) {
                fieldInfo.selection = fieldInfo.selection.filter(
                    (s) => ["1", "3"].includes(s[0])
                );
                this._filteredOnce = true;
            }
        };

        onWillStart(applyFilter);
        onWillUpdateProps(applyFilter);
    }
}

FilteredSelectionField.supportedTypes = ["selection"];
registry.category("fields").add("filtered_zns_type", FilteredSelectionField);
