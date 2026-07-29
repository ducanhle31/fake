/** @odoo-module **/

import { Component, useRef, useEffect } from "@odoo/owl";
import { registry } from "@web/core/registry";
export class YearPickerField extends Component {
    setup() {
        super.setup();
        this.root = useRef("root");

        useEffect(
            (el) => {
                if (el) {
                    window.$(el).yearpicker({
                        year: this.props.value || new Date().getFullYear(),
                        onChange: this.onChangeInput.bind(this)
                    })
                }
            },
            () => [this.root.el, this.props.value]
        );
    }

    get formattedValue() {
        return this.formatValue(this.props.value);
    }

    formatValue(value) {
        let formattedValue;
        try {
            formattedValue = parseInt(value);
        } catch {
            this.props.record.setInvalidField(this.props.name);
        }
        return formattedValue;
    }

    onChangeInput(ev) {
        let value;
        try {
            value = parseInt(ev);
        } catch {
            this.props.record.setInvalidField(this.props.name);
            return;
        }
        this.props.update(value);
    }
}
YearPickerField.template = 'th.year_picker';
registry.category("fields").add("year_picker", YearPickerField);

