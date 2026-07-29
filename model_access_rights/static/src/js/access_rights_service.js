/** @odoo-module */
import { registry } from "@web/core/registry";
import { rpc } from "@web/core/network/rpc";

export const accessRightsService = {
    start() {
        let cachedData = null;
        let isLoading = false;
        let loadingPromise = null;

        async function getAccessRights() {
            if (cachedData) {
                return cachedData;
            }
            
            if (isLoading) {
                return loadingPromise;
            }

            isLoading = true;
            loadingPromise = rpc("/web/dataset/call_kw", {
                model: 'access.right',
                method: 'hide_buttons',
                args: [],
                kwargs: {}
            }).then(data => {
                cachedData = data;
                isLoading = false;
                return data;
            }).catch(error => {
                isLoading = false;
                console.error("RPC Error:", error);
                return [];
            });

            return loadingPromise;
        }

        function clearCache() {
            cachedData = null;
        }

        return {
            getAccessRights,
            clearCache,
        };
    },
};

registry.category("services").add("accessRights", accessRightsService);
