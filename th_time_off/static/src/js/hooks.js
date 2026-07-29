/** @odoo-module */

import { useService } from "@web/core/utils/hooks";

const { useEnv } = owl;

export function useWflDays(props) {
    return (info) => {
        const date = luxon.DateTime.fromJSDate(info.date).toISODate();
        const stressDay = props.model.wflDaysDays[date];
        if (info.el.classList.contains('fc-disabled-day')) {
            return;
        }
        if (stressDay) {
            info.el.classList.add('o_calendar_offset');
        }
    }
}