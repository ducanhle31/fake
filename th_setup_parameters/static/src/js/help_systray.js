/** @odoo-module **/
/**
 * Hiển thị icon hướng dẫn ở góc dưới bên phải màn hình (position: absolute)
 */
import { Component, onWillStart, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class HelpFloatingIcon extends Component {
    static template = "th_setup_parameters.HelpFloatingIcon";

    setup() {
        this.orm = useService("orm");
        this.user = useService("user");
    }

    async onClickNavigate(ev) {
        ev.preventDefault();
        try {
            const links = await this.orm.searchRead("th.help.link", [["is_active", "=", true]], ["th_url"], { limit: 1 });
            const url = links && links.length ? links[0].th_url : false;
            if (url) {
            window.open(url, "_blank");
            } else {
            console.warn("Không tìm thấy liên kết hướng dẫn đang active.");
            }
        } catch (e) {
            console.error("Lỗi khi lấy liên kết hướng dẫn:", e);
        }
    }
}

registry.category("main_components").add("th_help_floating_icon", {
    Component: HelpFloatingIcon,
});
