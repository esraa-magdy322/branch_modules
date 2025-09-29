
from odoo import http, _, SUPERUSER_ID
from odoo.addons.portal.controllers.portal import CustomerPortal
from odoo.exceptions import AccessError, MissingError

from odoo.http import  request, consteq


class PortalAccount(CustomerPortal):

    @http.route(['/my/file/download/<int:record_id>'], type='http', auth="public", website=True)
    def portal_my_file_download(self, record_id, model=None, report_ref=None, access_token=None, report_type='pdf', download=False, **kw):
        try:
            record = request.env[model].sudo().browse(record_id)
        except (AccessError, MissingError):
            return request.redirect('/my')

        if report_type in ('html', 'pdf', 'text'):
            return self._show_report(model=record, report_type=report_type, report_ref=report_ref, download=download)
