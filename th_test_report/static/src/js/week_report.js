/** @odoo-module **/

import { registry } from '@web/core/registry';
const { Component, useState } = owl;
import { useService } from "@web/core/utils/hooks";

export class WeekReport extends Component {

    setup() {
        const now = new Date();
        const currentYear = now.getFullYear();
        const currentMonth = now.getMonth() + 1;

        this.rpc = useService("rpc");
        this.state = useState({
            userToken: "",
            tokenValid: false,
            merged: {},
            loading: true,
            team: 'DEV01',
            group: 'Tất cả',
            year: currentYear,
            month1: currentMonth,
            week1: 1,
            month2: currentMonth,
            week2: 2
        });
        this.loadUserToken();
    }

    async loadUserToken() {
        try {
            const result = await this.rpc("/op_token/get");
            if (result.token) {
                this.state.userToken = result.token;
                this.state.tokenValid = true;
                // Khi token hợp lệ → load dữ liệu báo cáo
                this.loadData();
            }
        } catch (err) {
            console.error("Lỗi tải token:", err);
        }
    }
    async saveToken() {
        if (!this.state.userToken) {
            alert("Token không được để trống!");
            return;
        }
        await this.rpc("/op_token/set", {
            token: this.state.userToken
        });

        this.state.tokenValid = true;
        this.loadData();
    }

    async loadData() {
        if (!this.state.tokenValid) return;
        try {
            const fetchAllTasks = async (team, group, year, month, week) => {
                let offset = 1;
                let total = 0;
                let allTasks = [];
                let firstGroups = null;

                do {
                    const params = {
                        field: 'cf104',
                        team: team,
                        year: year,
                        month: month,
                        week: week,
                        page_size: 100,
                        offset: offset,
                    }
                    if (group && group !== "Tất cả") {
                        params.group = group;
                    }

                    const data = await this.rpc('/work_packages', params);
                    if (!firstGroups && data.groups) firstGroups = data.groups;
                    const taskData = data._embedded?.elements || [];
                    allTasks = allTasks.concat(taskData);
                    total = data.total;
                    offset++;
                } while (allTasks.length < total);

                return {
                    groups: firstGroups || [],
                    elements: allTasks
                };
            };

            const [resWeek1, resWeek2] = await Promise.all([
                fetchAllTasks(this.state.team, this.state.group, this.state.year, this.state.month1, this.state.week1),
                fetchAllTasks(this.state.team, this.state.group, this.state.year, this.state.month2, this.state.week2),
            ])
            const taskWeek1 = this.parseGroupedTasks(resWeek1);
            const taskWeek2 = this.parseGroupedTasks(resWeek2);

            this.state.merged = this.mergeByProject(taskWeek1, taskWeek2);
        } catch (err) {
            console.error('Lỗi load báo cáo tuần: ',err);
        } finally {
            this.state.loading = false;
        }
    }

    onFilter() {
        this.state.loading = true;
        this.loadData();
    }

    parseGroupedTasks(response) {
        const groups = response.groups || [];
        const elements = response.elements || [];

        const result = {};
        let startIndex = 0;

        for (const g of groups) {
            const project = g.value || "Không có tên dự án";
            const count = g.count || 0;
            result[project] = elements.slice(startIndex, startIndex + count);
            startIndex += count;
        }
        return result;
    }

    mergeByProject(prev, next) {
        const projects = {};
        for (const p of Object.keys(prev || {})) {
            projects[p] = { prev: prev[p], next: [] };
        }
        for (const p of Object.keys(next || {})) {
            if (!projects[p]) projects[p] = { prev: [], next: [] };
            projects[p].next = next[p];
        }
        return projects;
    }

    /** Lọc nhanh frontend */
    // applyQuickFilter() {
    //     const { merged, selectedProject } = this.state;
    //     this.state.merged = merged.filter(r => {
    //         const projectTitle = r._links.project?.title || '';
    //
    //         return selectedProject.size === 0 || selectedProject.has(projectTitle);
    //
    //     });
    // }
    // toggleProjectFilter(project) {
    //     const next = new Set(this.state.selectedProject);
    //     if (next.has(project)) next.delete(project);
    //     else next.add(project);
    //     this.state.selectedProject = next;
    //     this.applyQuickFilter();
    // }
    // resetProject() {
    //     this.state.selectedProject = new Set();
    //     this.applyQuickFilter();
    // }
}

WeekReport.template = "th_test_report.WeekReport";
registry.category("actions").add("th_test_report.th-week-report", WeekReport);
