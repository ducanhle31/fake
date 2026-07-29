// odoo.define('whatsapp_mail_messaging.test', function (require) {
//     'use strict'
//     const FormController = require('web.FormController');
//     const core = require('web.core');
//     const _t = core._t;
//     const ExtendFormController = FormController.include({
//         saveRecord: function () {
//             let res = this._super.apply(this, arguments);
//             if (this.modelName == 'res.partner') {
//                 this.displayNotification({message: _t('Record Saved!'), type: 'success'});
//             }
//             return res;
//         }
//     })
// });

console.log('hiiiiiiiiiiiiiiiiii')

// /** @odoo-module **/
// import FormController from "web.FormController";
//
// FormController.include({
//     saveRecord: function (recordID, options) {
//         let res = this._super.apply(this, arguments);
//         if (this.modelName == 'res.partner') {
//             this.displayNotification({message: _t('Record Saved!'), type: 'success'});
//         }
//         return res;
//     },
// });