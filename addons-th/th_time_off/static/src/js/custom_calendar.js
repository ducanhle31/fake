/** @odoo-module **/

import { CalendarYearRenderer } from "@web/views/calendar/calendar_year/calendar_year_renderer";
import { patch } from "@web/core/utils/patch";
import {useWflDays} from "./hooks";


patch(CalendarYearRenderer.prototype, "my_calendar_view_patch", {
     setup() {
         this._super(...arguments)
         this.useWflDays = useWflDays(this.props);
     },

    onDayRender(info) {
        this._super(...arguments)
        this.useWflDays(info);
    }


})