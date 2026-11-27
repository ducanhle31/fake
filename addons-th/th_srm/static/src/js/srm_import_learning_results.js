/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import {registry} from '@web/core/registry';
import {listView} from '@web/views/list/list_view';
import {ListController} from '@web/views/list/list_controller';
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import rpc from 'web.rpc';

export class importLearningResults extends ListController {
    async setup() {
        super.setup()
        this.archiveEnabled = false;
        // this.isManager = await this.model.user.hasGroup("th_prm.group_prm_administrator");
    }

    async onClickImportLearningResults() {
        this.actionService.doAction('th_srm.th_import_leaning_wizard');
    }
}

export const srmListView = {
    ...listView,
    Controller: importLearningResults,
    buttonTemplate: "th_srm.importLearningResultsView.Buttons",
}

registry.category('views').add('th_import_learningre_sults', srmListView);

patch(ListController.prototype, 'th_srm.importLearningResultsView.Buttons', {
    setup() {
        this._super(...arguments);
        this.props.context = this.props.context || {};
    },
});
