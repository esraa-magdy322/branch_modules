# -*- coding: utf-8 -*-
# from odoo import http


# class InventoryValuationRef(http.Controller):
#     @http.route('/inventory_valuation_ref/inventory_valuation_ref', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/inventory_valuation_ref/inventory_valuation_ref/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('inventory_valuation_ref.listing', {
#             'root': '/inventory_valuation_ref/inventory_valuation_ref',
#             'objects': http.request.env['inventory_valuation_ref.inventory_valuation_ref'].search([]),
#         })

#     @http.route('/inventory_valuation_ref/inventory_valuation_ref/objects/<model("inventory_valuation_ref.inventory_valuation_ref"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('inventory_valuation_ref.object', {
#             'object': obj
#         })
