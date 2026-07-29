/** @odoo-module **/

import {formatDate} from "@web/core/l10n/dates";
import {registry} from "@web/core/registry";
import {Many2ManyTagsField} from "@web/views/fields/many2many_tags/many2many_tags_field";

export class SignerStatusField extends Many2ManyTagsField {
    get signers() {
        return this.props.value.records.map((record) => ({
            id: record.id,
            isSigned: Boolean(record.data.signed_on),
            name: record.data.display_name,
            signedOn: record.data.signed_on
                ? formatDate(record.data.signed_on, {format: "yyyy-MM-dd"})
                : false,
        }));
    }
}

SignerStatusField.template = "sign_oca.SignerStatusField";
SignerStatusField.supportedTypes = ["many2many", "one2many"];
SignerStatusField.fieldsToFetch = {
    ...Many2ManyTagsField.fieldsToFetch,
    signed_on: {name: "signed_on", type: "datetime"},
};

registry.category("fields").add("signer_status", SignerStatusField);
