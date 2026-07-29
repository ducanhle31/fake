/** @odoo-module **/

import {registry} from '@web/core/registry';
import {useService} from "@web/core/utils/hooks";

const { Component, useState } = owl;

export class UpdateTicketReport extends Component {

    setup() {
        const now = new Date();
        const currentYear = now.getFullYear();
        const currentMonth = now.getMonth() + 1;
        const currentDate = now.getDate();
        const currentWeek = Math.ceil(currentDate / 7);
        const savedFilters = JSON.parse(localStorage.getItem('reportFilters') || '{}');
        this.state = useState({
            userToken: "",
            tokenValid: false,
            rows: [],
            filteredRows: [],
            selectedForUpdate: new Set(),
            showUpdatePopup: false,
            updateValue: "",
            loading: true,
            system: savedFilters.system || 'UAT',
            pendingSystem: savedFilters.system || 'UAT',
            year: savedFilters.year || currentYear.toString(),
            month: savedFilters.month || currentMonth.toString(),
            week: savedFilters.week || currentWeek.toString(),
            time: '',
            totalTasks: 0,
            totalGoLive: 0,
            selectedProject: new Set(),
            selectedQa: new Set(),
            selectedDev: new Set(),
            selectedStatus: new Set(),
            selectedSystem: new Set(),
            projectList: [],
            qaList: [],
            devList: [],
            statusList: [],
            systemList: ['UAT', 'STAGING'],
            prGroups: {}
        });
        this.rpc = useService("rpc");
        this.notification = useService("notification");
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

    generateColor(name) {
        if (!name) return { bg: '#e9ecef', text: '#6c757d' }; // mặc định xám
        const hash = Array.from(name).reduce((acc, c) => c.charCodeAt(0) + ((acc << 5) - acc), 0);
        const hue = Math.abs(hash) % 360;
        return {
            bg: `hsl(${hue}, 70%, 90%)`,   // nền nhạt
            text: `hsl(${hue}, 60%, 35%)`  // chữ đậm cùng tông
        };
    }

    async loadData() {
        if (!this.state.tokenValid) return;
        try {
            let offset = 1;
            let total = 0;
            let tasks = [];
            const field = this.state.system === 'UAT' ? 'cf119' : 'cf120';

            do {
                const data = await this.rpc('/work_packages', {
                    field: field,
                    year: this.state.year,
                    month: this.state.month,
                    week: this.state.week,
                    time: this.state.time,
                    page_size: 100,
                    offset: offset
                });
                const taskData = data._embedded?.elements || [];
                tasks = tasks.concat(taskData);
                total = data.total;
                offset++;
            } while (tasks.length < total);

            // Tạo màu cho QA và DEV
            tasks = tasks.map(task => {
                const qa = task._links.customField98?.title;
                const dev = task._links.assignee?.title;
                const qaColor = this.generateColor(qa);
                const devColor = this.generateColor(dev);

                return {
                    ...task,
                    qaColor,
                    devColor
                };
            });

            // Gọi API lấy link PR hàng loạt cùng lúc
            const promises = tasks.map(async (task) => {
                const prHref = task._links.github_pull_requests?.href;
                if (prHref) {
                    try {
                        if (task.customField93) {
                            task.pr_links = (task.customField93 || "")
                                .split(',')
                                .map(link => link.trim())
                                .filter(link => link !== "");
                        } else {
                            const prData = await this.rpc("/pull_requests", {
                                url: prHref
                            });
                            task.pr_links = prData.links;
                        }
                    } catch (err) {
                        console.warn(`Lỗi khi fetch PR cho task ${task.id}:`, err);
                        task.pr_links = [];
                    }
                } else {
                    task.pr_links = [];
                }
                return task;
            });
            tasks = await Promise.all(promises);

            this.state.projectList = [...new Set(tasks.map(t => t._links.project?.title || ''))];
            this.state.qaList = [...new Set(tasks.map(t => t._links.customField98?.title || ''))];
            this.state.devList = [...new Set(tasks.map(t => t._links.assignee?.title || ''))];
            this.state.statusList = [...new Set(tasks.map(t => t._links.customField121?.title || ''))];

            this.state.selectedProject.clear();
            this.state.selectedQa.clear();
            this.state.selectedDev.clear();
            this.state.selectedStatus.clear();

            this.state.totalTasks = tasks.length || 0;
            this.state.totalGoLive = tasks.reduce((count, t) => {
                return t.customField96 ? count + 1 : count;
            }, 0);

            this.state.rows = tasks;
            this.state.filteredRows = tasks;
            this.state.prGroups = this.groupAndSortPrLinks(tasks);
        } catch (err) {
            console.error(err);
        } finally {
            this.state.loading = false;
        }
    }

    onFilter() {
        this.state.system = this.state.pendingSystem;
        const filters = {
            system: this.state.system,
            year: this.state.year,
            month: this.state.month,
            week: this.state.week
        }
        localStorage.setItem('reportFilters', JSON.stringify(filters));

        this.state.loading = true;
        this.loadData();
    }

    getRowClass(row) {
        const testTitle = (row._links.customField121?.title || '').toLowerCase();
        if (testTitle.includes('pass')) return 'row-pass';
        if (testTitle.includes('bug')) return 'row-bug';
        return '';
    }

    /** Cập nhật trạng thái lên UAT/STAGING */
    toggleSelectTask(taskId) {
        if (this.state.selectedForUpdate.has(taskId)) {
            this.state.selectedForUpdate.delete(taskId);
        } else {
            this.state.selectedForUpdate.add(taskId);
        }
    }
    toggleSelectAll() {
        if (this.state.selectedForUpdate.size === this.state.filteredRows.length) {
            this.state.selectedForUpdate.clear();
        } else {
            this.state.selectedForUpdate = new Set(
                this.state.filteredRows.map(r => r.id)
            );
        }
    }
    async confirmBulkUpdate() {
        const selectedTaskIds = [...this.state.selectedForUpdate];
        const customOptionId = this.state.updateValue === 'UAT' ? 132 : 133; // UAT là 132, STAGING là 133

        try {
            // Lấy dữ liệu các tasks cùng lúc
            const tasks = await Promise.all(selectedTaskIds.map(async (taskId) => {
                const taskInfo = await this.rpc("/work_package", { task_id: taskId });
                return {
                    taskId,
                    lockVersion: taskInfo.lockVersion,
                    customField122: taskInfo.customField122
                };
            }));

            // Xử lý và cập nhật tất cả tasks
            const updatePromises = tasks.map(async (task) => {
                const { taskId, lockVersion, customField122 } = task;
                const existingHref = customField122.some(item => item.href === `/api/v3/custom_options/${customOptionId}`);

                if (!existingHref) {
                    customField122.push({
                        href: `/api/v3/custom_options/${customOptionId}`
                    });
                }

                const patchData = {
                    "_links": {
                        "customField122": customField122
                    },
                    "lockVersion": lockVersion
                };

                await this.rpc('/work_package/update', {
                    task_id: taskId,
                    patch_data: patchData
                });
            });
            await Promise.all(updatePromises);

            this.notification.add(`Cập nhật ${this.state.selectedForUpdate.size} task thành công!`, {
                type: "success",
            });

            // Reload data
            this.state.loading = true;
            this.state.updateValue = "";
            this.state.selectedForUpdate.clear();
            this.state.showUpdatePopup = false;
            await this.loadData();
        } catch (err) {
            console.error("Lỗi khi cập nhật các task:", err);
        }
    }

    /** Lọc nhanh frontend */
    applyQuickFilter() {
        const { rows, selectedProject, selectedQa, selectedDev, selectedStatus, selectedSystem } = this.state;
        this.state.filteredRows = rows.filter(r => {
            const projectTitle = r._links.project?.title || '';
            const qaTitle = r._links.customField98?.title || '';
            const devTitle = r._links.assignee?.title || '';
            const statusTitle = r._links.customField121?.title || '';
            const systemTitle = r._links.customField122?.map(item => item.title) || [];

            const projectMatch = selectedProject.size === 0 || selectedProject.has(projectTitle);
            const qaMatch = selectedQa.size === 0 || selectedQa.has(qaTitle);
            const devMatch = selectedDev.size === 0 || selectedDev.has(devTitle);
            const statusMatch = selectedStatus.size === 0 || selectedStatus.has(statusTitle);
            const systemMatch = selectedSystem.size === 0 || systemTitle.some(title => selectedSystem.has(title));

            return projectMatch && qaMatch && devMatch && statusMatch && systemMatch;
        });
        this.state.totalTasks = this.state.filteredRows.length || 0;
        this.state.totalGoLive = this.state.filteredRows.reduce((count, t) => {
            return t.customField96 ? count + 1 : count;
        }, 0);
        this.state.prGroups = this.groupAndSortPrLinks(this.state.filteredRows);
    }
    toggleProjectFilter(project) {
        const next = new Set(this.state.selectedProject);
        if (next.has(project)) next.delete(project);
        else next.add(project);
        this.state.selectedProject = next;
        this.applyQuickFilter();
    }
    toggleQaFilter(qa) {
        const next = new Set(this.state.selectedQa);
        if (next.has(qa)) next.delete(qa);
        else next.add(qa);
        this.state.selectedQa = next;
        this.applyQuickFilter();
    }
    toggleDevFilter(dev) {
        const next = new Set(this.state.selectedDev);
        if (next.has(dev)) next.delete(dev);
        else next.add(dev);
        this.state.selectedDev = next;
        this.applyQuickFilter();
    }
    toggleStatusFilter(status) {
        const next = new Set(this.state.selectedStatus);
        if (next.has(status)) next.delete(status);
        else next.add(status);
        this.state.selectedStatus = next;
        this.applyQuickFilter();
    }
    toggleSystemFilter(sys) {
        const next = new Set(this.state.selectedSystem);
        if (next.has(sys)) next.delete(sys);
        else next.add(sys);
        this.state.selectedSystem = next;
        this.applyQuickFilter();
    }
    resetProject() {
        this.state.selectedProject.clear();
        this.applyQuickFilter();
    }
    resetQa() {
        this.state.selectedQa.clear();
        this.applyQuickFilter();
    }
    resetDev() {
        this.state.selectedDev.clear();
        this.applyQuickFilter();
    }
    resetStatus() {
        this.state.selectedStatus.clear();
        this.applyQuickFilter();
    }
    resetSystem() {
        this.state.selectedSystem.clear();
        this.applyQuickFilter();
    }

    /** Sắp xếp link PR theo hệ thống */
    groupAndSortPrLinks(tasks) {
        const systemMap = {};
        tasks.forEach(task => {
            const links = task.pr_links || [];
            links.forEach(link => {
                const match = link.match(/github\.com\/[^/]+\/([^/]+)\/pull\/(\d+)/);
                if (match) {
                    const system = match[1];
                    const prId = parseInt(match[2]);
                    if (!systemMap[system]) systemMap[system] = new Set();
                    systemMap[system].add(JSON.stringify({ link, prId }));
                }
            })
        });

        Object.keys(systemMap).forEach(system => {
            systemMap[system] = Array.from(systemMap[system])
                .map(item => JSON.parse(item))
                .sort((a, b) => a.prId - b.prId);
        });
        return systemMap;
    }
}

UpdateTicketReport.template = "th_test_report.UpdateTicket";
registry.category("actions").add("th_test_report.th-update-ticket", UpdateTicketReport);
