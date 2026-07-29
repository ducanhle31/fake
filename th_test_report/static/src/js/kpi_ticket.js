/** @odoo-module **/

import { registry } from '@web/core/registry';
const { Component, useState } = owl;
import { useService } from "@web/core/utils/hooks";

const DEV_LIST = {
    "72": "Bùi Trung Kiên", "57": "Nguyễn Đức Anh", "56": "Kiều Hồng Quang",
    "55": "Nguyễn Hoàng Luân", "54": "Phạm Đức Khiêm", "53": "Phùng Văn Duy",
    "52": "Trần Văn Ngợi", "51": "Trần Trung Kiên", "50": "Phạm Ngọc Tân",
    "49": "Đào Quốc Huy", "48": "Nguyễn Văn Hải", "46": "Nguyễn Tiến Đạt",
    "45": "Hoàng Quốc Anh", "44": "Nguyễn Đình Nguyên", "43": "Bùi Ngọc Sơn",
    "42": "Lê Đức Anh", "41": "Trần Viết Kỷ", "38": "Phạm Tuấn Vũ"
}

export class KpiTicketReport extends Component {

    setup() {
        const now = new Date();
        const firstDay = new Date(now.getFullYear(), now.getMonth(), 1).toLocaleDateString("en-CA");
        const lastDay = new Date(now.getFullYear(), now.getMonth() + 1, 0).toLocaleDateString("en-CA");
        const savedDev = localStorage.getItem('kpi_ticket_dev') || "";

        this.rpc = useService("rpc");
        this.state = useState({
            userToken: "",
            tokenValid: false,
            rows: [],
            loading: true,
            start_date: firstDay || "",
            end_date: lastDay || "",
            dev_id: savedDev,
            dev_name: DEV_LIST[savedDev] || "",
            devs: DEV_LIST,
        });
        this.loadUserToken();
    }

    async loadUserToken() {
        try {
            const result = await this.rpc("/op_token/get");
            if (result.token) {
                this.state.userToken = result.token;
                this.state.tokenValid = true;
                this.loadData();
            }
        } catch (err) {
            console.error("Lỗi tải token:", err);
        }
    }
    async saveToken() {
        if (!this.state.userToken) {
            alert("Token không được để trống!");
            return;
        }
        await this.rpc("/op_token/set", {
            token: this.state.userToken
        });

        this.state.tokenValid = true;
        this.loadData();
    }

    async loadData() {
        if (!this.state.tokenValid) return;
        try {
            let offset = 1;
            let total = 0;
            let tasks = [];
            do {
                const data = await this.rpc('/work_packages/kpi', {
                    dev_id: this.state.dev_id,
                    start_date: this.state.start_date,
                    end_date: this.state.end_date,
                    page_size: 100,
                    offset: offset
                });
                const taskData = data._embedded?.elements || [];
                tasks = tasks.concat(taskData);
                total = data.total;
                offset++;
            } while (tasks.length < total);
            this.state.rows = tasks;
        } catch (err) {
            console.error(err);
        } finally {
            this.state.loading = false;
        }
    }

    onFilter() {
        this.state.loading = true;
        localStorage.setItem("kpi_ticket_dev", this.state.dev_id);
        this.state.dev_name = DEV_LIST[this.state.dev_id];
        this.loadData();
    }

    formatSpentTime(isoDuration) {
        if (!isoDuration) return 0.0;
        const m = isoDuration.match(/^P(?:(\d+)D)?T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$/);
        if (!m) return 0.0;
        const days = parseInt(m[1] || "0", 10);
        const hours = parseInt(m[2] || "0", 10);
        const minutes = parseInt(m[3] || "0", 10);
        const seconds = parseInt(m[4] || "0", 10);

        return days * 24 + hours + minutes / 60 + seconds / 3600;
    }

    async kpiExportExcel() {
        const { dev_name, rows } = this.state;
        try {
            const response = await fetch('/kpi_ticket/excel', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    dev_name, rows
                })
            });
            if (!response.ok) throw new Error('Server trả lỗi');

            const blob = await response.blob();
            const filename = `Tổng hợp task ${dev_name}.xlsx`;
            const link = document.createElement('a');
            link.href = URL.createObjectURL(blob);
            link.download = filename;
            link.click();
            URL.revokeObjectURL(link.href);
        } catch (err) {
            console.error('Xuất Excel lỗi:', err);
            alert('Xuất Excel thất bại!')
        }
    }
}

KpiTicketReport.template = "th_test_report.KpiTicket";
registry.category("actions").add("th_test_report.th-kpi-ticket", KpiTicketReport);
