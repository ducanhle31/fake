/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { ListController } from "@web/views/list/list_controller";
import { useEffect } from "@odoo/owl";

// Patch vào ListController
patch(ListController.prototype, "list_scroll_memory", {
    setup() {
        this._super(...arguments);

        // Khôi phục scroll khi mount
        useEffect(() => {
            const renderer = this.rootRef?.el?.querySelector(".o_list_renderer");
            if (!renderer) return;
            console.log('props:', this.props)

            // Tạo key riêng theo model + domain để scroll không bị giữ khi domain khác
            const key = `scroll_${this.props.resModel}_${JSON.stringify(this.props.domain || [])}`;

            // Khôi phục scroll nếu đã lưu cho key hiện tại
            const saved = sessionStorage.getItem(key);
            if (saved && !isNaN(parseInt(saved, 10))) {
                const target = parseInt(saved, 10);
                const duration = 700; // thời gian scroll tổng cộng (ms)
                const start = renderer.scrollTop;
                const distance = target - start;
                let startTime = null;

                function animateScroll(timestamp) {
                    if (!startTime) startTime = timestamp;
                    const elapsed = timestamp - startTime;
                    const progress = Math.min(elapsed / duration, 1); // từ 0 → 1

                    // easing function (easeInOutQuad)
                    const ease = progress < 0.5
                        ? 2 * progress * progress
                        : -1 + (4 - 2 * progress) * progress;

                    renderer.scrollTop = start + distance * ease;

                    if (progress < 1) {
                        requestAnimationFrame(animateScroll);
                    }
                }
                requestAnimationFrame(animateScroll)
            }

            // Lắng nghe sự kiện scroll để lưu lại
            const handler = () => {
                sessionStorage.setItem(key, String(renderer.scrollTop));
            };
            renderer.addEventListener("scroll", handler);

            return () => renderer.removeEventListener("scroll", handler);
        }, () => []);
    },
});
