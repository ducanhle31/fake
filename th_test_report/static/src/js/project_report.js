/** @odoo-module **/

import { registry } from '@web/core/registry';
const { Component, useState } = owl;
import { useService } from "@web/core/utils/hooks";

export class MonthReport extends Component {

    setup() {
        const now = new Date();
        const currentYear = now.getFullYear();
        const currentMonth = now.getMonth() + 1;

        this.state = useState({
            userToken: "",
            tokenValid: false,
            rows: [],
            filteredRows: [],
            loading: true,
            team: 'DEV01',
            year: currentYear,
            month: currentMonth,
            totalProjects: 0,
            totalTasks: 0,
            totalTargets: 0,
            totalMD: 0,
            totalScore: 0,
            selectedProject: new Set(),
            selectedType: new Set(),
            selectedWeek: new Set(),
            selectedStatus: new Set(),
            selectedArise: new Set(),
            projectList: [],
            statusList: []
        });
        this.rpc = useService("rpc");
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
            let offset = 1;
            let total = 0;
            let tasks = [];

            do {
                const data = await this.rpc('/work_packages', {
                    field: 'cf104',
                    team: this.state.team,
                    year: this.state.year,
                    month: this.state.month,
                    page_size: 100,
                    offset: offset
                });
                const taskData = data._embedded?.elements || [];
                tasks = tasks.concat(taskData);
                total = data.total;
                offset++;
            } while (tasks.length < total);

            let rows = this.buildTaskTree(tasks).map(task => ({
                ...task,
                isDisplay: true,
                childrenVisible: true
            }));
            this.state.projectList = [...new Set(rows.map(r => r._links.project?.title || ''))];
            this.state.statusList = [...new Set(rows.map(r => r._links.status?.title || ''))];

            const MDTasks = rows.filter(t => Number(t.customField118) !== 0);
            this.state.totalProjects = new Set(rows.map(t => t._links.project?.title)).size;
            this.state.totalTasks = rows.length;
            this.state.totalTargets = MDTasks.length;
            this.state.totalMD = rows.reduce((sum, t) => sum + parseFloat(t.customField118 || '0'), 0);
            this.state.totalScore = MDTasks.reduce((sum, t) => sum + (parseFloat(t.customField18 || '0')), 0);

            this.state.rows = rows;
            this.state.filteredRows = rows;
        } catch (err) {
            console.error(err);
        } finally {
            this.state.loading = false;
        }
    }

    buildTaskTree(tasks) { //hàm xây cấu trúc cây phân cấp
        const taskMap = new Map(tasks.map(t => [t.id, t]));
        const roots = [];

        tasks.forEach(t => {
            const parentHref = t._links?.parent?.href;
            if (parentHref) {
                const parentId = parseInt(parentHref.split("/").pop(), 10);
                const parent = taskMap.get(parentId);
                if (parent) {
                    parent.children = parent.children || [];
                    parent.children.push(t);
                } else {
                    roots.push(t);
                }
            } else {
                roots.push(t);
            }
        });

        /** Duyệt cây và thêm level + prefixTitle */
        const result = [];
        const traverse = (task, level = 0) => {
            const prefix = "    ".repeat(level) + (level > 0 ? "╰── " : "");
            task.level = level;
            task.displayTitle = prefix + (task._links?.project?.title || "");
            result.push(task);
            if (task.children) {
                task.children.forEach(child => traverse(child, level + 1));
            }
        };

        roots.forEach(root => traverse(root));
        return result;
    }

    onFilter() {
        this.state.loading = true;
        this.loadData();
    }

    /** Lọc nhanh frontend */
    applyQuickFilter() {
        const { rows, selectedProject, selectedType, selectedWeek, selectedStatus, selectedArise } = this.state;
        this.state.filteredRows = rows.filter(r => {
            const projectTitle = r._links.project?.title || '';
            const typeTitle = r._links.customField117?.title || '';
            const weekStr = (r.customField104 || '').toString();
            const statusTitle = r._links.status?.title || '';
            const ariseVal = r.customField102 ? 'Có' : 'Không';

            const projectMatch = selectedProject.size === 0 || selectedProject.has(projectTitle);
            const typeMatch = selectedType.size === 0 || selectedType.has(typeTitle);
            let weekMatch = true;
            if (selectedWeek.size > 0) {
                weekMatch = [...selectedWeek].some(week =>
                    weekStr.includes(`W${week}`)
                );
            }
            const statusMatch = selectedStatus.size === 0 || selectedStatus.has(statusTitle);
            const ariseMatch = selectedArise.size === 0 || selectedArise.has(ariseVal);

            return projectMatch && typeMatch && weekMatch && statusMatch && ariseMatch;
        });
    }
    toggleProjectFilter(project) {
        const next = new Set(this.state.selectedProject);
        if (next.has(project)) next.delete(project);
        else next.add(project);
        this.state.selectedProject = next;
        this.applyQuickFilter();
    }
    toggleTypeFilter(type) {
        const next = new Set(this.state.selectedType);
        if (next.has(type)) next.delete(type);
        else next.add(type);
        this.state.selectedType = next;
        this.applyQuickFilter();
    }
    toggleWeekFilter(week) {
        const next = new Set(this.state.selectedWeek);
        if (next.has(week)) next.delete(week);
        else next.add(week);
        this.state.selectedWeek = next;
        this.applyQuickFilter();
    }
    toggleStatusFilter(status) {
        const next = new Set(this.state.selectedStatus);
        if (next.has(status)) next.delete(status);
        else next.add(status);
        this.state.selectedStatus = next;
        this.applyQuickFilter();
    }
    toggleAriseFilter(arise) {
        const next = new Set(this.state.selectedArise);
        if (next.has(arise)) next.delete(arise);
        else next.add(arise);
        this.state.selectedArise = next;
        this.applyQuickFilter();
    }
    resetProject() {
        this.state.selectedProject = new Set();
        this.applyQuickFilter();
    }
    resetType() {
        this.state.selectedType = new Set();
        this.applyQuickFilter();
    }
    resetWeek() {
        this.state.selectedWeek = new Set();
        this.applyQuickFilter();
    }
    resetStatus() {
        this.state.selectedStatus = new Set();
        this.applyQuickFilter();
    }
    resetArise() {
        this.state.selectedArise = new Set();
        this.applyQuickFilter();
    }

    toggleChildren(task) {
        if (!task._links.children?.length) return;
        const toggleIds = new Set();

        const collectAllChildIds = (parentTask) => {
            const children = parentTask._links?.children || [];
            children.forEach(child => {
                const id = parseInt(child.href.split("/").pop(), 10);
                toggleIds.add(id);

                // tìm task con trong danh sách rows để lấy children sâu hơn
                const childTask = this.state.rows.find(r => r.id === id);
                if (childTask && childTask._links?.children?.length) {
                    collectAllChildIds(childTask);
                }
            });
        };
        collectAllChildIds(task);

        this.state.filteredRows = this.state.filteredRows.map(row => {
            if (toggleIds.has(row.id)) {
                return {
                    ...row,
                    isDisplay: !task.childrenVisible
                }
            }
            return row;
        });

        task.childrenVisible = !task.childrenVisible;
    }

    async exportExcel() {
        const { team, year, month, totalProjects, totalTargets, totalTasks, totalMD, totalScore, filteredRows } = this.state;
        try {
            const response = await fetch('/work_packages/excel', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    team, year, month,
                    totalProjects, totalTargets, totalTasks, totalMD, totalScore,
                    rows: filteredRows
                })
            });
            if (!response.ok) throw new Error('Server trả lỗi');

            const blob = await response.blob();
            const filename = `Báo cáo task ${team}_Y${year}_M${month}.xlsx`;
            const link = document.createElement('a');
            link.href = URL.createObjectURL(blob);
            link.download = filename;
            link.click();
            URL.revokeObjectURL(link.href);
        } catch (err) {
            console.error('Xuất Excel lỗi:', err);
            alert('Xuất Excel thất bại!')
        }
    }
}

MonthReport.template = "th_test_report.MonthReport";
registry.category("actions").add("th_test_report.th-month-report", MonthReport);
