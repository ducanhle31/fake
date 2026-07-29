/** @odoo-module */
/**
 * This file will used to hide the selected options from the list view
 */
import { ListController} from '@web/views/list/list_controller';
import { patch} from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { applyAccessRights } from "./access_rights_helper";
const {onWillStart} = owl;
patch(ListController.prototype, 'model_access_rights/static/src/js/list_controller.js.ListController', {
/**
 * This function will used to hide the selected options from the list view
 */
    setup() {
        this._super();
        const accessRightsService = useService("accessRights");
        const userService = useService("user");
        
        onWillStart(async () => {
            try {
                const accessRights = await accessRightsService.getAccessRights();
                await applyAccessRights(this, accessRights, userService);
            } catch (error) {
                console.error("Error loading access rights:", error);
            }
        });
    }
});
