/** @odoo-module **/

import { ListController } from "@web/views/list/list_controller";
import { patch } from "@web/core/utils/patch";

// Patch ListController để thêm method xử lý Import cho th.input.data
patch(ListController.prototype, "th_payroll.ThInputData", {

    /**
     * Xử lý import task cho model th.input.data
     */
    async th_onImportTaskClick() {

        // Mở wizard import task
        await this.actionService.doAction("th_payroll.th_import_data_action");
    }
});
