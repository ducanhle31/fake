/** @odoo-module */

export async function applyAccessRights(controller, accessRights, userService) {
    const { resModel } = controller.props;
    
    for (const right of accessRights) {
        const group = `${right.module}.${right.group_name}`;
        
        if (resModel !== right.model) continue;
        
        if (await userService.hasGroup(group) && !userService.isAdmin) {
            applyRestrictions(controller, right);
        }
    }
}

function applyRestrictions(controller, right) {
    if (right.is_create_or_update) {
        // Form controller
        if (controller.canCreate !== undefined) {
            controller.canCreate = false;
        }
        // List controller
        if (controller.activeActions?.create !== undefined) {
            controller.activeActions.create = false;
        }
        // Kanban controller
        if (controller.props.archInfo?.activeActions) {
            controller.props.archInfo.activeActions.create = false;
            controller.props.archInfo.activeActions.edit = false;
        }
    }
    
    if (right.is_delete) {
        // Form controller
        if (controller.archInfo?.activeActions?.delete !== undefined) {
            controller.archInfo.activeActions.delete = false;
        }
        // List controller
        if (controller.activeActions?.delete !== undefined) {
            controller.activeActions.delete = false;
        }
        // Kanban controller
        if (controller.props.archInfo?.activeActions?.delete !== undefined) {
            controller.props.archInfo.activeActions.delete = false;
        }
    }
    
    if (right.is_archive !== undefined) {
        controller.archiveEnabled = !right.is_archive;
    }
    
    if (right.is_export && controller.isExportEnable !== undefined) {
        controller.isExportEnable = false;
    }
}
