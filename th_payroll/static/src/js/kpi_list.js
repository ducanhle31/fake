/** @odoo-module */

import { registry } from '@web/core/registry';
import { useService } from "@web/core/utils/hooks";
import { listView } from "@web/views/list/list_view";
import { ListController } from "@web/views/list/list_controller";
import { patch } from "@web/core/utils/patch";

export class KpiListController extends ListController {
    setup() {
        super.setup();
        this.action = useService("action");
    }

        _onclickUploadKpi()  {
        const { context, resModel } = this.env.searchModel;
        // this.action.doAction({
        //     type: "ir.actions.client",
        //     tag: "import",
        //     params: { model: resModel, context },
        // });
        this.action.doAction({
            name: this.env._t("Nhập lương KPI"),
            type: "ir.actions.act_window",
            res_model: "th.import.kpi",
            views: [[false, "form"]],
            target: "new",
        });
    }
}

registry.category('views').add('th_kpi_list', {
    ...listView,
    buttonTemplate: 'th_payroll.ListButtons',
    Controller: KpiListController,
});
