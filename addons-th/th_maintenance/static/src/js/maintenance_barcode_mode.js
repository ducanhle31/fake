odoo.define('th_maintenance.barcode_mode', function (require) {
    "use strict";

    var AbstractAction = require('web.AbstractAction');
    var core = require('web.core');
    var BarcodeScanner = require('@web/webclient/barcode/barcode_scanner');
    var rpc = require('web.rpc');
    var _t = core._t;

    var MaintenanceBarcodeMode = AbstractAction.extend({
        contentTemplate: 'maintenance_barcode_mode',

        events : {
            "click .o_maintenance_mobile_barcode_button": "open_mobile_scanner",
        },
        async open_mobile_scanner() {
            let error = null;
            let barcode = null;
            let self = this;
            try {
                barcode = await BarcodeScanner.scanBarcode();
            } catch (err) {
                error = err.error.message
            }

            if (barcode) {
                window.navigator.vibrate(100);

                rpc.query({
                    model: 'maintenance.equipment',
                    method: 'action_get_equipment_by_barcode',
                    args: [[], barcode]
                }).then(equipment_id => {
                    if (equipment_id){
                        self.do_action({
                            type: 'ir.actions.act_window',
                            res_model: 'maintenance.equipment',
                            views: [[false, 'form']],
                            res_id: equipment_id,
                            target: 'new',
                        })
                        document.getElementById('success').play();
                    } else {
                        document.getElementById('error').play();
                        self.displayNotification({
                            type: 'warning',
                            message: error || _t(`No equipment corresponding to Barcode '${barcode}'`)
                        })
                    }
                })
            } else {
                this.displayNotification({
                    type: 'warning',
                    message: error || _t('Please, Scan again !'),
                });
            }
    },

    });

core.action_registry.add('maintenance_barcode_mode', MaintenanceBarcodeMode);

return MaintenanceBarcodeMode;

});