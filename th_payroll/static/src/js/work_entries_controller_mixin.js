odoo.define('th_payroll.ThWorkEntryPayrollControllerMixin', function (require) {
    'use strict';

    var core = require('web.core');
    var time = require('web.time');

    var _t = core._t;
    var QWeb = core.qweb;
    const {ConfirmationDialog} = require("@web/core/confirmation_dialog/confirmation_dialog");
    const {AlertDialog} = require("@web/core/confirmation_dialog/confirmation_dialog");

    var ThWorkEntryThPayrollControllerMixin = {
        /**
         * @override
         */
        updateButtons: function() {
            this._super.apply(this, arguments);

            if(!this.$buttons) {
                return;
            }

            var records = this._fetchRecords();
            var hasConflicts = records.some(function (record) { return record.state === 'conflict'; });
            var allValidated = records.every(function (record) { return record.state === 'validated'; });
            var generateButton = this.$buttons.find('.btn-payslip-generate');
            var confirmButton = this.$buttons.find('.btn-confirm-attendance');

            if (!allValidated && records.length !== 0) {
                generateButton.show();
                generateButton.replaceWith(this._renderGeneratePayslipButton(hasConflicts));
                confirmButton.show();
                confirmButton.replaceWith(this._renderConfirmAttendanceButton(hasConflicts));
            } else {
                generateButton.hide();
                confirmButton.hide();
            }
        },

        /*
            Private
        */
       _renderConfirmAttendanceButton: function(disabled) {
            return $(QWeb.render('hr_work_entry.work_entry_button', {
                button_text: _t("Chốt Công"),
                event_class: 'btn-confirm-attendance',
                primary: true,
                disabled: disabled,
            })).on('click', this._onConfirmAttendance.bind(this));
       },

        _renderWorkEntryButtons: function() {
            let buttons = $('<span>').append(QWeb.render('hr_work_entry.work_entry_button', {
                button_text: _t("Regenerate Work Entries"),
                event_class: 'btn-regenerate-work-entries',
            }));
            if (this.controlPanelProps.action.xml_id) {
                return buttons.prepend(this._renderConfirmAttendanceButton());
            }
            // else if (this.controlPanelProps.action.xml_id) {
            //     return buttons.prepend(this._renderGeneratePayslipButton());
            // }
            else {
                return buttons
            }
        },

        _confirmAttendance: function () {
            this.trigger_up('do_action', {
                action: 'th_payroll.action_confirm_from_work_entries',
                options: {
                    additional_context: {
                        default_date_start: time.date_to_str(this.firstDay),
                        default_date_end: time.date_to_str(this.lastDay),
                        active_employee_ids: this._getActiveEmployeeIds(),
                    },
                },
            });
        },

        _onConfirmAttendance: function (e) {
            debugger
            this._confirmAttendance()
            this.ControlPanel.env.services.dialog.add(ConfirmationDialog, {
                    title: "Xác nhận",
                    body: "Các dữ liệu trên đã được xác nhận!",
                    confirm: async () => this.reload(),
                    cancel: () => {},
                });
        },
    };

    return ThWorkEntryThPayrollControllerMixin;

});
