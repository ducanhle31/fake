odoo.define("th_base_import_async.import_patch", function (require) {
    "use strict";

    const DataImport = require("base_import.import").DataImport;

    DataImport.include({
        start: function () {
            var res = this._super.apply(this, arguments);

            // Gắn sự kiện hiện/ẩn ô chunk size
            this.$el.on("change", "#oe_import_queue", function () {
                if ($(this).is(":checked")) {
                    $("#chunk_size_wrapper").show();
                } else {
                    $("#chunk_size_wrapper").hide();
                }
            });

            return res;
        },

        import_options() {
            const options = this._super(...arguments);
            options.use_queue = this.$("#oe_import_queue").is(":checked");

            const chunk_size = parseInt(this.$("#oe_chunk_size").val());
            if (!isNaN(chunk_size) && chunk_size > 0) {
                options.chunk_size = chunk_size;
            }

            return options;
        },
    });
});
