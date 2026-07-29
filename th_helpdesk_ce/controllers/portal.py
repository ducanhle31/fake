import base64

from odoo import http, _
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal, pager as portal_pager


class ThHelpdeskPortal(CustomerPortal):
    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "th_ticket_count" in counters:
            values["th_ticket_count"] = request.env["th.helpdesk.ticket"].search_count(self._get_th_ticket_domain())
        return values

    def _get_th_ticket_domain(self):
        partner = request.env.user.partner_id
        return ["|", ("th_partner_id", "=", partner.id), ("create_uid", "=", request.env.user.id)]

    @http.route(["/my/th-tickets", "/my/th-tickets/page/<int:page>"], type="http", auth="user", website=True)
    def portal_th_tickets(self, page=1, sortby="date", search=None, search_in="all", filterby="all", **kw):
        Ticket = request.env["th.helpdesk.ticket"]
        domain = self._get_th_ticket_domain()
        if search:
            if search_in == "number":
                domain += [("th_number", "ilike", search)]
            elif search_in == "description":
                domain += [("th_description", "ilike", search)]
            else:
                domain += ["|", "|", ("th_number", "ilike", search), ("th_name", "ilike", search), ("th_description", "ilike", search)]
        if filterby == "open":
            domain += [("th_stage_closed", "=", False)]
        elif filterby == "closed":
            domain += [("th_stage_closed", "=", True)]
        sortings = {"date": "create_date desc", "name": "th_name", "stage": "th_stage_id"}
        order = sortings.get(sortby, "create_date desc")
        total = Ticket.search_count(domain)
        pager = portal_pager(url="/my/th-tickets", total=total, page=page, step=20, url_args={"sortby": sortby, "search": search, "search_in": search_in, "filterby": filterby})
        tickets = Ticket.search(domain, order=order, limit=20, offset=pager["offset"])
        values = {
            "tickets": tickets,
            "page_name": "th_ticket",
            "pager": pager,
            "sortby": sortby,
            "search": search,
            "search_in": search_in,
            "filterby": filterby,
        }
        return request.render("th_helpdesk_ce.portal_my_th_tickets", values)

    @http.route(["/my/th-ticket/<int:ticket_id>"], type="http", auth="user", website=True)
    def portal_th_ticket_detail(self, ticket_id, **kw):
        ticket = request.env["th.helpdesk.ticket"].browse(ticket_id)
        if not ticket.exists() or not (ticket.th_partner_id == request.env.user.partner_id or ticket.create_uid == request.env.user):
            return request.redirect("/my")
        return request.render("th_helpdesk_ce.portal_my_th_ticket", {"ticket": ticket, "page_name": "th_ticket"})

    @http.route(["/new/th-ticket"], type="http", auth="user", website=True, methods=["GET", "POST"], csrf=True)
    def portal_new_th_ticket(self, **post):
        if request.httprequest.method == "POST":
            vals = {
                "th_name": post.get("th_name") or _("Portal Ticket"),
                "th_description": post.get("th_description"),
                "th_partner_id": request.env.user.partner_id.id,
                "th_partner_name": request.env.user.partner_id.name,
                "th_partner_email": request.env.user.partner_id.email,
                "th_is_help_web": True,
            }
            if post.get("th_category_id"):
                vals["th_category_id"] = int(post.get("th_category_id"))
            if post.get("th_topic_id"):
                vals["th_topic_id"] = int(post.get("th_topic_id"))
            ticket = request.env["th.helpdesk.ticket"].sudo().create(vals)
            files = request.httprequest.files.getlist("attachments")
            for upload in files:
                if upload.filename:
                    attachment = request.env["ir.attachment"].sudo().create({
                        "name": upload.filename,
                        "datas": base64.b64encode(upload.read()),
                        "res_model": "th.helpdesk.ticket",
                        "res_id": ticket.id,
                    })
                    ticket.sudo().write({"th_attachment_ids": [(4, attachment.id)]})
            return request.redirect("/submitted/th-ticket?ticket_id=%s" % ticket.id)
        categories = request.env["th.helpdesk.category"].sudo().search([("active", "=", True)])
        topics = request.env["th.helpdesk.topic"].sudo().search([("active", "=", True)])
        return request.render("th_helpdesk_ce.portal_new_th_ticket", {"categories": categories, "topics": topics})

    @http.route(["/submitted/th-ticket"], type="http", auth="user", website=True)
    def portal_submitted_th_ticket(self, ticket_id=None, **kw):
        ticket = request.env["th.helpdesk.ticket"].sudo().browse(int(ticket_id)) if ticket_id else False
        return request.render("th_helpdesk_ce.portal_submitted_th_ticket", {"ticket": ticket})

    @http.route(["/my/th-ticket/<int:ticket_id>/close"], type="http", auth="user", website=True, methods=["POST"], csrf=True)
    def portal_close_th_ticket(self, ticket_id, **post):
        ticket = request.env["th.helpdesk.ticket"].browse(ticket_id)
        if ticket.exists() and ticket.th_partner_id == request.env.user.partner_id:
            stage = request.env["th.helpdesk.stage"].sudo().search([("th_closed", "=", True), ("th_close_from_portal", "=", True)], limit=1)
            if stage:
                ticket.sudo().write({"th_stage_id": stage.id})
                ticket.sudo().message_post(body=_("Ticket closed from portal."))
        return request.redirect("/my/th-ticket/%s" % ticket_id)
