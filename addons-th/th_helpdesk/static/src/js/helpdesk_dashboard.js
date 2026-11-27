odoo.define('th_helpdesk.kanban_record', function (require) {
    "use strict";
    var KanbanRecord = require('web.KanbanRecord');

    KanbanRecord.include({

        _openRecord: function () {
            if (this.modelName === 'th.helpdesk.category' && this.$('.o_helpdesk_ticket_btn').length) {
                 this.$('.o_helpdesk_ticket_btn').click();
            } else {
                this._super.apply(this, arguments);
            }
        },

    })
})