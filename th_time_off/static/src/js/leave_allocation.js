/** @odoo-module **/

import { registry } from '@web/core/registry';
import { listView } from '@web/views/list/list_view';
import { ListController } from '@web/views/list/list_controller';
import { useService } from "@web/core/utils/hooks";
const { onWillStart, useComponent } = owl;
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import rpc from 'web.rpc';

export class LeaveAllocationListController extends ListController {
    setup(){
        super.setup()
        this.archiveEnabled = false;
    }
};

export const leaveAllocationListView = {
    ...listView,
    Controller: LeaveAllocationListController,
}
registry.category('views').add('leave_allocation_list', leaveAllocationListView);
