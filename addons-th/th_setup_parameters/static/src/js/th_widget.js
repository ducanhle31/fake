/** @odoo-module **/

import { registry } from "@web/core/registry";
import { _lt } from "@web/core/l10n/translation";
import { useInputField } from "@web/views/fields/input_field_hook";
import { standardFieldProps } from "@web/views/fields/standard_field_props";
import { Component } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { useState, onMounted, onWillUnmount } from "@odoo/owl";

export class TreeUrlField extends Component {
    async setup() {
        this.orm = useService("orm");
        this.rpc = useService("rpc");
        this.router = useService("router");
        this.state = useState({ actionId: "", activeId: '', actionIdUrl: '' });

        useInputField({ getValue: () => this.props.value || "" });

        const updateActiveId = () => {
            const hash = window.location.hash;
            const activePart = hash.match(/active_id=\d+/);
            const idPart = hash.match(/id=\d+/);
            // Nếu active_id không có → fallback sang id
            this.state.activeId = activePart
                ? activePart[0].split("=")[1]
                : idPart
                    ? idPart[0].split("=")[1]
                    : "";
        };

        // Gọi ngay khi mount
        onMounted(() => {
            updateActiveId();
            window.addEventListener("hashchange", updateActiveId);
        });

        // Gỡ listener khi component unmount
        onWillUnmount(() => {
            window.removeEventListener("hashchange", updateActiveId);
        });




    }

    get formattedHref() {
        let model = this.props.record.resModel
        let id = this.props.record.resId
        let url_origin = self.origin
        let get_menu = self.location.hash ? self.location && self.location.hash : ''
        let menu_xml = ''
        if (get_menu != '') {
            menu_xml = get_menu.split('&')[1]
        }

        let activeId = this.state.activeId;

        let actionId = this.props.actId ? this.props.actId : '';
        let viewId = this.props.viewId ? this.props.viewId : ''

        let url = url_origin + '/web?#action=' + actionId + '&active_id=' + activeId + '&view_type=form&model=' + model + '&id=' + id.toString() + '&view_id=' + viewId
        let value = "";
        if (typeof this.props.value === "string") {
            const shouldaddPrefix = !(this.props.websitePath || this.props.value.includes("://") || /^\//.test(this.props.value));

            value = shouldaddPrefix ? url : this.props.value;
        }
        return value;
    }
}

TreeUrlField.template = "web.UrlField";
TreeUrlField.displayName = _lt("URL");
TreeUrlField.supportedTypes = ["char"];

TreeUrlField.props = {
    ...standardFieldProps,
    placeholder: { type: String, optional: true },
    text: { type: String, optional: true },
    websitePath: { type: Boolean, optional: true },
    viewId: { type: [String,Number], optional: true },
    actId: { type: [String,Number], optional: true },
};

TreeUrlField.extractProps = ({ attrs }) => {
    return {
        text: attrs.text,
        websitePath: attrs.options.website_path,
        placeholder: attrs.placeholder,
        viewId: attrs.options.th_view_id,
        actId: attrs.options.action_id,
    };
};


registry.category("fields").add("tree_url", TreeUrlField);
