/** @odoo-module **/

let isSearching = false;

document.addEventListener("keydown", function (ev) {
    if (ev.key !== "Enter") {
        return;
    }
    const target = ev.target;
    if (!target || target.tagName !== "INPUT") {
        return;
    }

    // Kiểm tra xem input có thuộc thanh tìm kiếm của Lễ tân không
    const searchPanel = target.closest(".th_reception_search_panel");
    const isPhoneSearch = target.closest('div[name="phone_search"]') || target.classList.contains("th_reception_phone_input");

    if (!searchPanel && !isPhoneSearch) {
        return;
    }

    // Nếu đang ở ô chọn ngành học (Many2one) và dropdown danh sách gợi ý đang mở thì để Enter chọn item
    const isMajorField = target.closest('div[name="major_id"]');
    if (isMajorField) {
        const hasOpenDropdown = document.querySelector(".o-autocomplete--dropdown, .dropdown-menu.show, .ui-autocomplete:visible");
        if (hasOpenDropdown) {
            return;
        }
    }

    // Ngăn chặn sự kiện mặc định
    ev.preventDefault();
    ev.stopPropagation();

    if (isSearching) {
        return;
    }
    isSearching = true;
    setTimeout(() => {
        isSearching = false;
    }, 600);

    // Bắn sự kiện input, change và blur để Odoo commit giá trị vào record model
    target.dispatchEvent(new Event("input", { bubbles: true }));
    target.dispatchEvent(new Event("change", { bubbles: true }));
    target.blur();

    // Kích hoạt nút tra cứu sau một khoảng ngắn
    setTimeout(function () {
        const container = searchPanel || target.closest(".o_form_view") || document;
        const searchBtn = container.querySelector('button[name="action_search_customer"].th_reception_btn_search') ||
                          container.querySelector('button[name="action_search_customer"]');
        if (searchBtn && !searchBtn.disabled) {
            searchBtn.click();
        }
    }, 50);
}, true);
