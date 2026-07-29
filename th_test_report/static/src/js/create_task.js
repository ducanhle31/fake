/** @odoo-module **/

import { registry } from '@web/core/registry';
const { Component, useState } = owl;
import { useService } from "@web/core/utils/hooks";

const USER_LIST = [
    { id: "72", name: "Bùi Trung Kiên" }, { id: "57", name: "Nguyễn Đức Anh" }, { id: "56", name: "Kiều Hồng Quang" },
    { id: "55", name: "Nguyễn Hoàng Luân" }, { id: "54", name: "Phạm Đức Khiêm" }, { id: "53", name: "Phùng Văn Duy" },
    { id: "52", name: "Trần Văn Ngợi" }, { id: "51", name: "Trần Trung Kiên" }, { id: "50", name: "Phạm Ngọc Tân" },
    { id: "49", name: "Đào Quốc Huy" }, { id: "48", name: "Nguyễn Văn Hải" }, { id: "46", name: "Nguyễn Tiến Đạt" },
    { id: "45", name: "Hoàng Quốc Anh" }, { id: "44", name: "Nguyễn Đình Nguyên" }, { id: "43", name: "Bùi Ngọc Sơn" },
    { id: "42", name: "Lê Đức Anh" }, { id: "41", name: "Trần Viết Kỷ" }, { id: "38", name: "Phạm Tuấn Vũ" },
    { id: "39", name: "Trần Thị Phương Loan" }, { id: "24", name: "Phạm Huyền" }, { id: "22", name: "Thương Ngô" },
    { id: "21", name: "Diễm Đỗ" }, { id: "19", name: "Quỳnh Nguyễn" }, { id: "18", name: "Dung Phan" }
];

export class CreateTask extends Component {

    setup() {
        this.rpc = useService("rpc");
        this.notification = useService("notification");

        this.state = useState({
            loading: true,
            userToken: "",
            tokenValid: false,
            // data
            projects: [],
            types: [],
            statuses: [],
            users: USER_LIST,
            subject: "",
            description: "",
            startDate: "",
            dueDate: "",
            customField104: "",
            type_id: "",
            status_id: "",
            project_id: "",
            assignee_id: "",
            responsible_id: "",
            customField102: false,
            parent_id: "",
            // import
            fileUpload: false,
            taskData: []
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
        try {
            if (!this.state.tokenValid) return;
            const [projectRes, typeRes, statusRes] = await Promise.all([
                this.rpc("/project", {}),
                this.rpc("/type", {}),
                this.rpc("/status", {}),
            ]);
            if (projectRes.error) {
                console.error("Lỗi lấy project:", projectRes.message);
            } else {
                this.state.projects = projectRes.projects || [];
            }
            if (typeRes.error) {
                console.error("Lỗi lấy type:", typeRes.message);
            } else {
                this.state.types = typeRes.types || [];
            }
            if (statusRes.error) {
                console.error("Lỗi lấy status:", statusRes.message);
            } else {
                this.state.statuses = statusRes.statuses || [];
            }
        } catch (err) {
            console.error("Lỗi loadData:", err);
        } finally {
            this.state.loading = false;
        }
    }

    async createTask() {
        try {
            this.state.loading = true;
            const data = await this.rpc('/work_package/create', {
                subject: this.state.subject,
                description: this.state.description,
                startDate: this.state.startDate,
                dueDate: this.state.dueDate,
                customField104: this.state.customField104,
                type_id: this.state.type_id,
                status_id: this.state.status_id,
                project_id: this.state.project_id,
                assignee_id: this.state.assignee_id,
                responsible_id: this.state.responsible_id,
                customField102: this.state.customField102,
                parent_id: this.state.parent_id
            });
            if (data.error) {
                this.notification.add(data.error || "Tạo task thất bại", {
                    type: "danger",
                });
                return;
            }
            this.notification.add("Đã tạo task thành công!", {
                type: "success",
            });
            this.resetForm()
        } catch (err) {
            console.error("Lỗi tạo task", err);
            this.notification.add("Đã xảy ra lỗi khi tạo task. Vui lòng thử lại.", {
                type: "danger",
            });
        } finally {
            this.state.loading = false;
        }
    }

    resetForm() {
        this.state.project_id = "";
        this.state.type_id = "";
        this.state.status_id = "";
        this.state.subject = "";
        this.state.description = "";
        this.state.startDate = "";
        this.state.dueDate = "";
        this.state.customField104 = "";
        this.state.assignee_id = "";
        this.state.responsible_id = "";
        this.state.customField102 = false;
        this.state.parent_id = ""
    }
    isCreateDisabled() {
        return (
            this.state.loading ||
            !this.state.project_id ||
            !this.state.type_id ||
            !this.state.status_id ||
            !this.state.subject
        );
    }

    /** Download excel mẫu **/
    downloadFile() {
        const filePath = "/th_test_report/static/description/import_task.xlsx";
        // Tạo một liên kết tạm thời để tải file
        const link = document.createElement('a');
        link.href = filePath;
        link.download = 'import_task.xlsx';
        link.click();
    }

    /** Import excel **/
    handleFileUpload(event) {
        const file = event.target.files[0];  // Lấy file người dùng chọn
        if (!file) return;

        const reader = new FileReader();
        reader.onload = async (e) => {
            const fileData = e.target.result;
            const base64FileData = fileData.split(",")[1];
            try {
                // Gửi file lên Odoo
                const response = await this.rpc('/work_packages/import', {
                    file: base64FileData,
                    project_data: this.state.projects,
                    type_data: this.state.types,
                    status_data: this.state.statuses,
                    user_data: this.state.users
                });

                if (response.error) {
                    this.notification.add(response.message || "Lỗi khi tải file.", { type: "danger" });
                    return;
                }

                // Đánh dấu file đã được upload thành công
                this.state.fileUpload = true;
                this.notification.add("File đã được upload thành công!", { type: "success" });
            } catch (err) {
                console.error("Lỗi upload file", err);
                this.notification.add("Có lỗi xảy ra khi upload file.", { type: "danger" });
            }
        };
        reader.readAsDataURL(file);  // Đọc file dưới dạng DataURL
    }

}

CreateTask.template = "th_test_report.CreateTask";
registry.category("actions").add("th_test_report.th-create-task", CreateTask);
