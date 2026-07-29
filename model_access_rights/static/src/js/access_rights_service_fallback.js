/** @odoo-module */
import { registry } from "@web/core/registry";

// Fallback service using traditional RPC method
export const accessRightsServiceFallback = {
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
            
            // Use traditional require method as fallback
            const rpc = require('web.rpc');
            
            loadingPromise = rpc.query({
                model: 'access.right',
                method: 'hide_buttons',
            }).then(data => {
                cachedData = data;
                isLoading = false;
                return data;
            }).catch(error => {
                isLoading = false;
                console.error("RPC Error:", error);
                // Return empty array on error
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

// registry.category("services").add("accessRights", accessRightsService);
registry.category("services").add("accessRights", accessRightsServiceFallback);
