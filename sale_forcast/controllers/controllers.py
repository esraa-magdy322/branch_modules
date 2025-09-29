# -*- coding: utf-8 -*-
# from odoo import http


# class SaleOrderForcasted(http.Controller):
#     @http.route('/sale_forcast/sale_forcast', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/sale_forcast/sale_forcast/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('sale_forcast.listing', {
#             'root': '/sale_forcast/sale_forcast',
#             'objects': http.request.env['sale_forcast.sale_forcast'].search([]),
#         })

#     @http.route('/sale_forcast/sale_forcast/objects/<model("sale_forcast.sale_forcast"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('sale_forcast.object', {
#             'object': obj
#         })
