odoo.define('th_crm.university_kanban_record', function (require) {
    "use strict";
    var KanbanRecord = require('web.KanbanRecord');

    KanbanRecord.include({

        _openRecord: function () {
            if (this.modelName === 'th.origin' && this.$('.o_open_crm_lead_btn').length) {
                 this.$('.o_open_crm_lead_btn').first().click();
            } else {
                this._super.apply(this, arguments);
            }
        },

    })
})