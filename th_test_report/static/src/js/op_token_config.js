/** @odoo-module */

import { registry } from "@web/core/registry";
import { Component, useState } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

export class OpTokenConfig extends Component {

    setup() {
        this.state = useState({
            name: "",
            login: "",
            token: "",
            loading: true,
            saving: false
        });
        this.rpc = useService("rpc");
        this.loadData();
    }

    async loadData() {
        try {
            const data = await this.rpc("/op_token/get", {});
            this.state.name = data.name;
            this.state.login = data.login;
            this.state.token = data.token;
        } finally {
            this.state.loading = false;
        }
    }

    async saveToken() {
        this.state.saving = true;
        try {
            await this.rpc("/op_token/set", { token: this.state.token });
            alert("Đã lưu token!");
        } catch (e) {
            alert("Lỗi lưu token");
        } finally {
            this.state.saving = false;
        }
    }

}

OpTokenConfig.template = "th_test_report.OpTokenConfig";
registry.category("actions").add("th_test_report.th-op-token", OpTokenConfig);
