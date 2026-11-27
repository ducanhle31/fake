/** @odoo-module **/

import { registerMessagingComponent } from '@mail/utils/messaging_component';

const { Component } = owl;

class ThCustomApproval extends Component {

    /**
     * @returns {ThCustomApprovalView}
     */
    get thCustomApprovalView() {
        return this.props.record;
    }

}

Object.assign(ThCustomApproval, {
    props: { record: Object },
    template: 'th_custom_approvals.ThCustomApproval',
});

registerMessagingComponent(ThCustomApproval);
