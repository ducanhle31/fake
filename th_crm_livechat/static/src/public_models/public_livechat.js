/** @odoo-module **/

import {registerPatch} from '@mail/model/model_core';
import {attr, many, one} from '@mail/model/model_field';

registerPatch({
    name: 'PublicLivechat',
    recordMethods: {
        async createLivechatChannel() {
            let th_cookie = document.cookie
            let params = this.messaging.publicLivechatGlobal.livechatButtonView.widget._prepareGetSessionParameters()
            let odoo_utm_campaign = th_cookie.match(new RegExp('odoo_utm_campaign' + '=([^;]+)')) != null ? th_cookie.match(new RegExp('odoo_utm_campaign' + '=([^;]+)'))[0].split('=')[1] : ''
            let odoo_utm_source = th_cookie.match(new RegExp('odoo_utm_source' + '=([^;]+)')) != null ? th_cookie.match(new RegExp('odoo_utm_source' + '=([^;]+)'))[0].split('=')[1] : ''
            let odoo_utm_medium = th_cookie.match(new RegExp('odoo_utm_medium' + '=([^;]+)')) != null ? th_cookie.match(new RegExp('odoo_utm_medium' + '=([^;]+)'))[0].split('=')[1] : ''
            params['odoo_utm_campaign'] = odoo_utm_campaign
            params['odoo_utm_source'] = odoo_utm_source
            params['odoo_utm_medium'] = odoo_utm_medium

            const livechatData = await this.messaging.rpc({
                route: "/im_livechat/get_session",
                params: params,
            });
            if (!livechatData || !livechatData.operator_pid) {
                this.update({data: clear()});
                deleteCookie("im_livechat_session");
                this.messaging.publicLivechatGlobal.chatWindow.widget.renderChatWindow();
            } else {
                this.update({data: livechatData});
                this.widget.data = livechatData;
                this.updateSessionCookie();
            }
        },
    }
});

