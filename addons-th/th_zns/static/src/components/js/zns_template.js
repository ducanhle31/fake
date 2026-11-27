/** @odoo-module **/

import { registry } from '@web/core/registry';
const { Component, useState, onWillStart } = owl;
import { useService } from "@web/core/utils/hooks";

export class ZnsTemplateForm extends Component {
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.router = useService("router");
        // Lấy ID bản ghi đang preview nếu có
        this.templateId = this.props.action.context.active_id || null;

        this.state = useState({
            name: '',
            th_template_type: '',
            th_tag: '',
            mode: 'logo',
            imageBase64: '',
            logoBase64: '',
            logoDarkBase64: '',
            th_body_title: '',
            th_body_paragraph_1: '',
            th_body_paragraph_2: '',
            templates: [],
            selectedId: null,
            line: [
                { id: null, title: "", des: { id: null, name: "" } }
            ],
            deletedLineIds: [],
            type_button: [],
            type_button_value: '',
            type_params: [],            // [[id,label], ...]
            type_params_value: '',
            button_content: '',
            footer_buttons: [],
            deletedButtonIds: [],
            banks: [],
            bank: '',
            bank_name: '',
            bank_zip: '',
            bank_account_holder: "",
            bank_account_number: "",
            bank_amount: "",
            bank_transfer_note: "",
            showForm1: false,
            showForm2: false,
            button_content2: '',
            type_button_value2: '',
            button_url2: '',
            items: [],
            loading: true
        });

        // Map key → label (đang dùng ở nơi khác nếu cần)
        this.typeLabels = {
            '1': 'ZNS tùy chỉnh',
            '2': 'ZNS xác thực',
            '3': 'ZNS yêu cầu thanh toán',
            '4': 'ZNS voucher',
            '5': 'ZNS Đánh giá dịch vụ',
        };

        this.tagLabels = {
            '1': 'Giao dịch',
            '2': 'Chăm sóc khách hàng',
            '3': 'Hậu mãi',
        };

        if (this.templateId) {
            const saved1 = localStorage.getItem(`zns_show_form1_${this.templateId}`);
            const saved2 = localStorage.getItem(`zns_show_form2_${this.templateId}`);

            this.state.showForm1 = saved1 === "true";
            this.state.showForm2 = saved2 === "true";
        } else {
            this.state.showForm1 = false;
            this.state.showForm2 = false;
        }


        this.toggleForm = () => {
            if (!this.state.showForm1 && !this.state.showForm2) {
                // cả 2 đều false thì bật form1
                this.state.showForm1 = true;
                localStorage.setItem(`zns_show_form1_${this.templateId}`, this.state.showForm1);
            } else if (this.state.showForm1 && !this.state.showForm2) {
                // form1 đã mở rồi, thì bật form2
                this.state.showForm2 = true;
                localStorage.setItem(`zns_show_form2_${this.templateId}`, this.state.showForm2);
            }
        };


        this.hideForm1 = () => {
            if (this.state.button_id) {
                this.state.deletedButtonIds = [...this.state.deletedButtonIds, this.state.button_id];
            }
            this.state.showForm1 = false;  // ẩn card 1
            this.state.type_button_value = '';
            this.state.button_content = '';
            this.state.button_url = '';
            this.state.button_id = null;
            localStorage.setItem(`zns_show_form1_${this.templateId}`, "false");
        };

        this.hideForm2 = () => {
            if (this.state.button_id2) {
                this.state.deletedButtonIds = [...this.state.deletedButtonIds, this.state.button_id2];
            }
            this.state.showForm2 = false;  // ẩn card 2
            this.state.type_button_value2 = '';
            this.state.button_content2 = '';
            this.state.button_url2 = '';
            this.state.button_id2 = null;
            localStorage.setItem(`zns_show_form2_${this.templateId}`, "false");
        };

        onWillStart(async () => {
            // Lấy options cho params (selection label)
            await this.loadTypeParams();

            // Hiển thị chú thích param
            const fget = await this.orm.call("th.zns.param", "fields_get", [[ "name" ], ["selection"]]);
            const selection = Object.fromEntries(fget?.name?.selection || []);
            // lấy data
            const rows = await this.orm.searchRead("th.zns.param", [], ["name","th_key","th_limit"]);
            this.state.items = rows.map(r => ({
                label: selection[r.name] || r.name,
                key: r.th_key,
                limit: r.th_limit || null,
            }));
            this.state.loading = false;

            if (this.templateId) {
                const data = await this.orm.read('th.zns.template', [this.templateId], [
                    'name',
                    'th_template_type',
                    'th_tag',
                    'th_body_title',
                    'th_body_paragraph_1',
                    'th_body_paragraph_2',
                    'th_body_table_line_ids',
                    'th_header_image',
                    'th_header_logo',
                    'th_header_logo_dark',
                    "th_footer_button",
                    "th_bank_id",
                    "th_bank_account_holder",
                    "th_bank_account_number",
                    "th_bank_amount",
                    "th_bank_transfer_note",
                    "state",
                ]);

                const dataButton = await this.orm.searchRead(
                    'th.zns.button',
                    [['th_zns_template_id', '=', this.templateId]],
                    ['id','name','th_action','th_type']
                );

                // Banks cho selection
                const banks = await this.orm.searchRead("res.bank", [], ["id", "name", "zip"]);
                this.state.banks = banks;

                if (dataButton.length === 1) {
                    // nút 1
                    this.state.button_id = dataButton[0].id;
                    this.state.button_content = dataButton[0].name;
                    this.state.button_url = dataButton[0].th_action;
                    this.state.type_button_value = dataButton[0].th_type || '';

                    // clear nút 2
                    this.state.button_id2 = null;
                    this.state.button_content2 = '';
                    this.state.button_url2 = '';
                    this.state.type_button_value2 = '';
                } else if (dataButton.length === 2) {
                    // nút 1
                    this.state.button_id = dataButton[0].id;
                    this.state.button_content = dataButton[0].name;
                    this.state.button_url = dataButton[0].th_action;
                    this.state.type_button_value = dataButton[0].th_type || '';

                    // nút 2
                    this.state.button_id2 = dataButton[1].id;
                    this.state.button_content2 = dataButton[1].name;
                    this.state.button_url2 = dataButton[1].th_action;
                    this.state.type_button_value2 = dataButton[1].th_type || '';
                } else {
                    // clear cả 2
                    this.state.button_id = null;
                    this.state.button_content = '';
                    this.state.button_url = '';
                    this.state.type_button_value = '';

                    this.state.button_id2 = null;
                    this.state.button_content2 = '';
                    this.state.button_url2 = '';
                    this.state.type_button_value2 = '';
                }


                const record = data[0];
                this.state.name = record.name;
                this.state.recordState = record.state;
                this.state.th_template_type = record.th_template_type;
                this.state.th_tag = record.th_tag;
                this.state.th_body_title = record.th_body_title;
                this.state.th_body_paragraph_1 = record.th_body_paragraph_1;
                this.state.th_body_paragraph_2 = record.th_body_paragraph_2;

                // Ngân hàng
                this.state.bank = record.th_bank_id ? record.th_bank_id[0] : "";
                this.state.bank_account_holder = record.th_bank_account_holder || "";
                this.state.bank_account_number = record.th_bank_account_number || "";
                this.state.bank_amount = record.th_bank_amount || "";
                this.state.bank_transfer_note = record.th_bank_transfer_note || "";
                this.state.bank_name = record.th_bank_id ? record.th_bank_id[1] : "";

                // Image/Logo mode
                this.state.imageBase64 = record.th_header_image || '';
                this.state.logoBase64 = record.th_header_logo || '';
                this.state.logoDarkBase64 = record.th_header_logo_dark || '';
                if (record.th_header_image) this.state.mode = 'image';
                else if (record.th_header_logo) this.state.mode = 'logo';
                else this.state.mode = 'logo';

                // Load bảng line (có id)
                const lineRecords = record.th_body_table_line_ids.length > 0
                    ? await this.orm.read(
                        'th.zns.template.table.line',
                        record.th_body_table_line_ids,
                        ['name', 'th_param_id']
                    )
                    : [];

                // Map lines về dạng chuẩn
                this.state.line = lineRecords.length > 0
                  ? lineRecords.map(l => ({
                      id: l.id,
                      title: l.name || '',
                      des: {
                        id: l.th_param_id ? parseInt(l.th_param_id[0]) : null,
                        name: l.th_param_id ? l.th_param_id[1] : ""
                      }
                    }))
                  : [{ id: null, title: '', des: { id: null, name: "" } }];

                // Lấy schema field cho button type (nếu cần hiển thị nhãn)
                this.state.type_button = await this.orm.call(
                    "th.zns.button",
                    "fields_get",
                    [["th_type"]],
                    {}
                );
            }
        });
    }

    /** ===== Helpers cho selection label ===== */
    async _getSelectionMap(model, fieldName) {
        const fieldsInfo = await this.orm.call(model, "fields_get", [[fieldName], ["selection"]]);
        const sel = fieldsInfo?.[fieldName]?.selection || [];
        return Object.fromEntries(sel); // { key: label }
    }

    async loadTypeParams() {
      // 1) Lấy tất cả param: trả về {id, name(key)}
      const dataParams = await this.orm.searchRead("th.zns.param", [], ["id", "name"]);

      // 2) Lấy selection map cho field name: key -> label
      const nameMap = await this._getSelectionMap("th.zns.param", "name");

      // 3) Tạo options: [id, label]
      this.state.type_params = (dataParams || []).map((it) => [it.id, nameMap[it.name] || it.name]);

      // 4) Chuẩn hóa line để luôn có dạng {id?, title:"", des:{id:"", name:""}}
      this.state.line = (this.state.line || []).map((ln) => ({
        id: ln.id || null,
        title: ln.title || "",
        des: {
          id: ln.des?.id || "",
          name: ln.des?.name || "",
        },
      }));
    }

    /** ===== Event handlers ===== */

    // Khi chọn template từ dropdown (nếu có)
    onSelectTemplate(ev) {
        const selectedId = parseInt(ev.target.value);
        this.state.selectedId = selectedId;
    }

    get selectedTemplate() {
        return this.state.templates.find(t => t.id === this.state.selectedId) || {};
    }

    setMode(mode) {
        this.state.mode = mode;
        if (mode === 'image') this.state.logoBase64 = '';
        else if (mode === 'logo') this.state.imageBase64 = '';
    }

    // Thêm dòng mới
    addLine() {
        this.state.line = [
            ...this.state.line,
            { id: null, title: "", des: { id: null, name: "" } }
        ];
    }

    // Xóa dòng
    deleteLine(index) {
        const line = this.state.line[index];
        if (!line) return;

        // Nếu có id (record đã tồn tại trong DB) thì lưu vào danh sách cần xoá
        if (line.id) {
            this.state.deletedLineIds.push(line.id);
        }

        // Xoá trên UI
        this.state.line = this.state.line.filter((_, i) => i !== index);
    }

    onImageUpload(ev) {
        const file = ev.target.files[0];
        if (!file) return;

        // check type
        const allowedTypes = ["image/jpeg", "image/png"];
        if (!allowedTypes.includes(file.type)) {
            this.notification.add("Ảnh phải là file JPG hoặc PNG!", {type: "danger"});
            return;
        }

        // check size (500 KB)
        if (file.size > 500 * 1024) {
            this.notification.add("Ảnh không được vượt quá 500 KB!", { type: "danger" });
            return;
        }

        // check tỉ lệ 16:9
        const img = new Image();
        img.onload = () => {
            const ratio = img.width / img.height;
            const expected = 16 / 9;
            if (Math.abs(ratio - expected) > 0.01) { // cho phép sai số nhỏ
                this.notification.add("Ảnh phải có tỉ lệ 16:9!", {type: "danger"});
                return;
            }

            // OK thì đọc base64
            const reader = new FileReader();
            reader.onload = () => {
                const base64 = reader.result.split(",")[1];
                this.state.imageBase64 = base64;
            };
            reader.readAsDataURL(file);
        };
        img.src = URL.createObjectURL(file);
    }


    onLogoUpload(ev) {
        const file = ev.target.files[0];
        if (!file) return;

        // check theo type
        const allowedTypes = ["image/png"];
        if (!allowedTypes.includes(file.type)) {
            this.notification.add("Logo phải là file PNG!", {type: "danger"});
            return;
        }

        // check size (500 KB)
        if (file.size > 500 * 1024) {
            this.notification.add("Ảnh không được vượt quá 500 KB!", { type: "danger" });
            return;
        }

        // check kích thước (400x96)
        const img = new Image();
        img.onload = () => {
            if (img.width !== 400 || img.height !== 96) {
                this.notification.add("Logo phải có kích thước 400x96 px!", {type: "danger"});
                return;
            }

            // OK thì đọc base64
            const reader = new FileReader();
            reader.onload = () => {
                const base64 = reader.result.split(",")[1];
                this.state.logoBase64 = base64;
            };
            reader.readAsDataURL(file);
        };
        img.src = URL.createObjectURL(file);
    }


    onLogoDarkUpload(ev) {
        const file = ev.target.files[0];
        if (!file) return;

        // check theo type
        const allowedTypes = ["image/png"];
        if (!allowedTypes.includes(file.type)) {
            this.notification.add("Logo Dark phải là file PNG!", {type: "danger"});
            return;
        }

        // check size (500 KB)
        if (file.size > 500 * 1024) {
            this.notification.add("Ảnh không được vượt quá 500 KB!", { type: "danger" });
            return;
        }

        // check kích thước (400x96)
        const img = new Image();
        img.onload = () => {
            if (img.width !== 400 || img.height !== 96) {
                this.notification.add("Logo Dark phải có kích thước 400x96 px!", {type: "danger"});
                return;
            }

            // OK thì đọc base64
            const reader = new FileReader();
            reader.onload = () => {
                const base64 = reader.result.split(",")[1];
                this.state.logoDarkBase64 = base64;
            };
            reader.readAsDataURL(file);
        };
        img.src = URL.createObjectURL(file);
    }


    previewImage() {
        return 'data:image/png;base64,' + (this.state.mode === 'image' ? this.state.imageBase64 : this.state.logoBase64);
    }

    async saveTemplate() {
        // Validate fields
        const title = String(this.state.th_body_title || "").trim();
        if (!title || title.length < 9 || title.length > 65) {
            this.notification.add("Tiêu đề bắt buộc, từ 9–65 ký tự", { type: "danger" });
            return;
        }
        const body_paragraph = String(this.state.th_body_paragraph_1 || "").trim();
        if (!body_paragraph || body_paragraph.length < 9 || body_paragraph.length > 400) {
            this.notification.add("Văn bản bắt buộc, 9–400 ký tự", { type: "danger" });
            return;
        }
        if ((body_paragraph.match(/<.*?>/g) || []).length > 10) {
            this.notification.add("Không quá 10 param trong văn bản", { type: "danger" });
            return;
        }
        const lines = this.state.line || [];
        if (lines.length < 2 || lines.length > 8) {
            this.notification.add("Table phải có 2–8 dòng", { type: "danger" });
            return;
        }
        for (const l of this.state.line || []) {
            const t = String(l.title || "").trim();
            if (!t || t.length < 3 || t.length > 36) {
                this.notification.add("Title bắt buộc, 3–36 ký tự", {type: "danger"});
                return;
            }

            const d = String(l.des?.name || "").trim();
            if (!d || d.length < 3 || d.length > 90) {
                this.notification.add("Description bắt buộc, 3–90 ký tự", {type: "danger"});
                return;
            }
        }
        // Validate images
        if (this.state.mode === 'logo') {
            if (!this.state.logoBase64 || !this.state.logoDarkBase64) {
                this.notification.add("Cần upload đủ cả 2 logo", { type: "danger" });
                return;
            }
        } else if (this.state.mode === 'image') {
            if (!this.state.imageBase64) {
                this.notification.add("Ảnh chính bắt buộc", { type: "danger" });
                return;
            }
        }
        // Validate template bắt buộc có button
        const hasBtn1 = this.state.button_content && this.state.button_content.trim() !== "";
        const hasBtn2 = this.state.button_content2 && this.state.button_content2.trim() !== "";
        if (!hasBtn1 && !hasBtn2) {
            this.notification.add("Mẫu tin bắt buộc phải có ít nhất 1 nút hành động", { type: "danger" });
            return;
        }
        // Validate nút
        const content = String(this.state.button_content || "").trim();
        if (content) {
            if (content.length < 5 || content.length > 30) {
                this.notification.add("Nội dung nút phải từ 5–30 ký tự!", { type: "danger" });
                return;
            }
            // check không chứa param
            if (/<.*?>/.test(content)) {
                this.notification.add("Nội dung nút chỉ bao gồm text cố định, không được chứa param!", { type: "danger" });
                return;
            }
        }

        // Kiểu nút là bắt buộc
        if ((this.state.showForm1 && !this.state.type_button_value) ||
            (this.state.showForm2 && !this.state.type_button_value2)) {
            this.notification.add("Loại nút là bắt buộc khi sử dụng Nút thao tác", { type: "danger" });
            return;
        }

        // ==== Validate bank info ====
        const accountName = String(this.state.bank_account_holder || "").trim();
        if (accountName) {
            if (accountName.length < 1 || accountName.length > 100) {
                this.notification.add("Tên tài khoản phải từ 1–100 ký tự!", { type: "danger" });
                return;
            }
            if (/<.*?>/.test(accountName)) {
                this.notification.add("Tên tài khoản chỉ được nhập text cố định!", { type: "danger" });
                return;
            }
        }

        const accountNumber = String(this.state.bank_account_number || "").trim();
        if (accountNumber) {
            if (accountNumber.length < 1 || accountNumber.length > 100) {
                this.notification.add("Số tài khoản phải từ 1–100 ký tự!", { type: "danger" });
                return;
            }
            if (/<.*?>/.test(accountNumber)) {
                this.notification.add("Số tài khoản chỉ được nhập text cố định!", { type: "danger" });
                return;
            }
        }

        const amount = String(this.state.bank_amount || "").trim();
        if (amount) {
            const paramMatches = amount.match(/<.*?>/g) || [];
            if (paramMatches.length === 0) {
                // fix text
                const numericValue = parseInt(amount.replace(/,/g, ""), 10);
                if (isNaN(numericValue) || numericValue < 2000 || numericValue > 500_000_000) {
                    this.notification.add("Số tiền phải từ 2,000 đến 500,000,000 VND!", { type: "danger" });
                    return;
                }
            } else {
                // param
                for (const p of paramMatches) {
                    const paramName = p.slice(1, -1);
                    const paramDef = this.state.params?.find(pr => pr.name === paramName);
                    if (!paramDef || paramDef.type !== "Bank transfer note" || paramDef.length > 12) {
                        this.notification.add(`Param ${p} trong số tiền không hợp lệ!`, { type: "danger" });
                        return;
                    }
                }
            }
        }

        const note = String(this.state.bank_transfer_note || "").trim();
        if (note) {
            const paramMatches = note.match(/<.*?>/g) || [];
            if (paramMatches.length === 0) {
                // fix text
                if (note.length < 1 || note.length > 90) {
                    this.notification.add("Nội dung chuyển khoản phải từ 1–90 ký tự!", { type: "danger" });
                    return;
                }
            } else {
                // param
                for (const p of paramMatches) {
                    const paramName = p.slice(1, -1);
                    const paramDef = this.state.params?.find(pr => pr.name === paramName);
                    if (!paramDef || paramDef.type !== "Bank transfer note" || paramDef.length > 90) {
                        this.notification.add(`Param ${p} trong nội dung chuyển khoản không hợp lệ!`, { type: "danger" });
                        return;
                    }
                }
            }
        }

        // Build One2many command cho line
        const line_ids = [];
        // Xử lý xoá
        if (this.state.deletedLineIds?.length) {
          for (const id of this.state.deletedLineIds) {
            line_ids.push([2, id, 0]); // unlink
          }
        }
        // Xử lý create/update
        for (const line of (this.state.line || [])) {
          const th_param_id = line?.des?.id ? parseInt(line.des.id) : false;
          const payload = {name: line.title || "",th_param_id,};
          if (line.id) line_ids.push([1, line.id, payload]); // update
          else         line_ids.push([0, 0, payload]);      // create
        }

        // Footer buttons
        const button_ids = [];
        if (this.state.deletedButtonIds?.length) {
            this.state.deletedButtonIds.forEach((id) => button_ids.push([2, id, 0]));
        }
        if (this.state.button_content) {
            const buttonData = {
                name: this.state.button_content,
                th_action: this.state.button_url,
                th_type: this.state.type_button_value,
            };
            if (this.state.button_id) button_ids.push([1, this.state.button_id, buttonData]);
            else button_ids.push([0, 0, buttonData]);
        }
        // button 2
        if (this.state.button_content2) {
            const buttonData2 = {
                name: this.state.button_content2,
                th_action: this.state.button_url2,
                th_type: this.state.type_button_value2,
            };
            if (this.state.button_id2) button_ids.push([1, this.state.button_id2, buttonData2]);
            else button_ids.push([0, 0, buttonData2]);
        }

        const payload = {
            name: this.state.name,
            th_template_type: this.state.th_template_type,
            th_tag: this.state.th_tag,
            th_body_title: this.state.th_body_title,
            th_body_paragraph_1: this.state.th_body_paragraph_1,
            th_body_paragraph_2: this.state.th_body_paragraph_2,
            th_header_image: this.state.mode === 'image' ? this.state.imageBase64 : false,
            th_header_logo: this.state.mode === 'logo' ? this.state.logoBase64 : false,
            th_header_logo_dark: this.state.mode === 'logo' ? this.state.logoDarkBase64 : false,
            th_body_table_line_ids: line_ids,
            th_footer_button: button_ids,
            th_bank_id: this.state.bank || false,
            th_bank_account_holder: this.state.bank_account_holder || "",
            th_bank_account_number: this.state.bank_account_number || "",
            th_bank_amount: this.state.bank_amount ? parseFloat(this.state.bank_amount) : 0,
            th_bank_transfer_note: this.state.bank_transfer_note || "",
        };

        try {
            if (this.templateId) {
                await this.orm.write('th.zns.template', [this.templateId], payload);
                this.notification.add("Cập nhật mẫu thành công", { type: 'success' });
                this.state.deletedLineIds = [];
                this.state.deletedButtonIds = [];
            }
        } catch (error) {
            this.notification.add("Có lỗi khi lưu: " + error.message, { type: 'danger' });
        }
    }

    navigateBack() {
        window.history.back();
    }

    updateField(idx, field, value) {
        const newLine = [...this.state.line];
        const old = newLine[idx] || { id: null, title: "", des: { id: "", name: "" } };
        newLine[idx] = { ...old, [field]: value };
        this.state.line = newLine;
    }

    onChangeTypeParam(e, i_index) {
      const raw = e.target.value;                      // "" | "123"
      const id = raw ? parseInt(raw) : null;           // int | null
      const rec = this.state.type_params.find(p => String(p[0]) === String(raw));
      const name = rec ? rec[1] : "";

      const newLine = [...this.state.line];
      const old = newLine[i_index] || { id: null, title: "", des: { id: null, name: "" } };
      newLine[i_index] = { ...old, des: { id, name } };
      this.state.line = newLine;
    }

    setTitleBody(e) { this.state.th_body_title = e.target.value; }
    setBodyParagraph1(e) { this.state.th_body_paragraph_1 = e.target.value; }
    setBodyParagraph2(e) { this.state.th_body_paragraph_2 = e.target.value; }
    setButtonContent(e) { this.state.button_content = e.target.value; }
    setButtonUrl(e) { this.state.button_url = e.target.value; }
    onChangeTypeButton(e) { this.state.type_button_value = e.target.value; }
    setButtonContent2(e) { this.state.button_content2 = e.target.value; }
    setButtonUrl2(e) { this.state.button_url2 = e.target.value; }
    onChangeTypeButton2(e) { this.state.type_button_value2 = e.target.value; }

    onChangeBank(ev) {
        const bankId = parseInt(ev.target.value);
        this.state.bank = bankId || "";
        const selected = this.state.banks.find(b => b.id === bankId);
        this.state.bank_zip = selected ? selected.zip : "";
        this.state.bank_name = selected ? selected.name : "";
    }
}

ZnsTemplateForm.template = 'th_zns.ZnsTemplateLivePreview';
registry.category('actions').add('th_zns.th_action_zns', ZnsTemplateForm);
