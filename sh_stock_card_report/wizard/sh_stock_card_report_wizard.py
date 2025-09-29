# -*- coding: utf-8 -*-
# Part of Softhealer Technologies.

from odoo import models, fields, api,_
from xlwt.Style import easyfont
import xlwt
from odoo.exceptions import UserError
import base64
import io
from datetime import date
import json


class StockCardReportWizard(models.TransientModel):
    _name = 'sh.stock.card.report.wizard'
    _description = 'Stock Card Report Wizard'

    sh_from_date = fields.Date(string='From Date', required=True)
    sh_to_date = fields.Date(string='To Date', required=True)
    sh_warehouse_id = fields.Many2one(
        comodel_name='stock.warehouse', string='Warehouse', required=True)
    sh_location_id = fields.Many2one(
        comodel_name='stock.location', string='Location', required=True)
    sh_company_id = fields.Many2one(
        comodel_name='res.company', string='Company', required=True)
    sh_select_product_cat = fields.Selection([('product', 'Product'), (
        'category', 'Category')], string="Group BY Product - Category", default='product', required=True)
    sh_product_ids = fields.Many2many(
        comodel_name='product.product', string='Product', domain=[('type', '=', 'consu')])
    sh_category_ids = fields.Many2many(
        comodel_name='product.category', string='Category')
    sh_domain = fields.Char(
        string='Domain', compute='_compute_location_domain', store=True)
    sh_domain_warehouse = fields.Char(
        string='Warehouse Domain', compute='_compute_location_domain', store=True)

    @api.depends('sh_warehouse_id', 'sh_company_id')
    def _compute_location_domain(self):
        for rec in self:
            domain = [('id', '<', 0)]
            sh_domain_ware = [('id', '<', 0)]
            ''' Compute For add domain in, location(Warehouse-wise)  '''
            if rec.sh_company_id:
                sh_domain_ware = [
                    ('company_id', '=', self.sh_company_id.id)]
            if rec.sh_warehouse_id:
                inventory_loss_location = self.env['stock.location'].sudo().search(
                    [('usage', '=', 'inventory'), ('company_id', '=', self.sh_company_id.id)])
                location_ids = self.env['stock.location'].sudo().search([]).sudo().filtered(
                    lambda x: x.warehouse_id.id == rec.sh_warehouse_id.id)
                if location_ids:
                    domain = [('id', 'in',  location_ids.ids +
                               inventory_loss_location.ids)]
            rec.sh_domain = json.dumps(domain)
            rec.sh_domain_warehouse = json.dumps(sh_domain_ware)

    @api.onchange('sh_from_date', 'sh_to_date')
    def onchange_check_date(self):
        ''' Validation You can only select to-date greater than From-date '''
        if self.sh_from_date and self.sh_to_date:
            if self.sh_from_date > self.sh_to_date:
                raise UserError('From date must be less than To date.')

    def sh_print_stock_report(self):
        '''Call action of qweb pdf report.'''
        datas = self.read()[0]
        res = self.env.ref(
            'sh_stock_card_report.sh_stock_card_report_action').report_action([], data=datas)
        return res

    def get_xls_report(self):
        self.ensure_one()
        user = self.env.user
        stock_card_dict = {}
        # Prepare dictionary category wise
        if self.sh_select_product_cat == 'category':
            category_list = []
            product_dict = {}
            if self.sh_category_ids:
                sh_category = self.env['product.category'].sudo().search(
                    [('id', 'in', self.sh_category_ids.ids)])
            else:
                sh_category = self.env['product.category'].sudo().search([
                    ('id', '>', 0)])
            for category in sh_category:
                product_dict[category.display_name] = []
                stock_card_dict[category.display_name] = {}
                sh_products = self.env['product.product'].sudo().search(
                    [('categ_id', '=', category.id), ('type', '=', 'consu')])
                if sh_products:
                    sh_current_date = date.today()
                    for product in sh_products:
                        move_date = False
                        origin = False
                        in_qty = 0.0
                        out_qty = 0.0
                        close_stock = 0.0
                        negative_qty_open = 0.0
                        positive_qty_open = 0.0
                        purchase_qty_open = 0.0
                        sale_qty_open = 0.0
                        open_stock = 0.0
                        lines_list = []
                        total_out_qty = 0.0
                        total_in_qty = 0.0
                        scrap_qty = 0.0
                        transfer = 0.0
                        onhand = 0.0
                        scrap_stock_qty = 0.0
                        # Calculate Opeing Balance

                        stock_adjustment_negative_open = self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'internal'), ('location_dest_id.usage', '=', 'inventory'), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)])
                        stock_adjustment_positive_open = self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'inventory'), ('location_dest_id.usage', '=', 'internal'), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_dest_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)])
                        stock_adjustment_negative_location_open = sum(self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'internal'), ('location_dest_id.usage', '=', 'inventory'), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_dest_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)]).mapped('product_uom_qty'))
                        stock_adjustment_positive_location_open = sum(self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'inventory'), ('location_dest_id.usage', '=', 'internal'), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)]).mapped('product_uom_qty'))
                        for adjustment in stock_adjustment_negative_open:
                            negative_qty_open += adjustment.product_uom_qty
                        for adjustment in stock_adjustment_positive_open:
                            positive_qty_open += adjustment.product_uom_qty
                        stock_move_sale = self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', False), ('company_id', '=', self.sh_company_id.id)])
                        sale_order_domain_open = [
                            ('date', '>=', self.sh_from_date),
                            ('date', '<=', sh_current_date),
                            ('product_id', '=', product.id),
                            ('state', '=', 'done'),
                            ('move_id', 'in', stock_move_sale.ids),
                            ('company_id', '=', self.sh_company_id.id),
                            '|',
                            ('location_id', '=', self.sh_location_id.id),
                            ('location_dest_id', '=', self.sh_location_id.id)
                        ]
                        sale_stock_order_open = self.env['stock.move.line'].sudo().search(
                            sale_order_domain_open)
                        scrap_stock = self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', True), ('location_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)])
                        if scrap_stock:
                            for scrap in scrap_stock:
                                scrap_qty += scrap.product_uom_qty
                        product_onhand = self.env['stock.quant'].sudo().search(
                            [('location_id', '=', self.sh_location_id.id), ('product_id', '=', product.id)], limit=1)
                        if product_onhand:
                            onhand = product_onhand.quantity
                        scrap_stock_minus = self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', True), ('location_dest_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)])
                        if scrap_stock_minus:
                            for scrap in scrap_stock_minus:
                                scrap_stock_qty += scrap.product_uom_qty
                        if sale_stock_order_open:
                            for order in sale_stock_order_open:
                                if order.picking_id.picking_type_id.code == "incoming":
                                    purchase_qty_open += order.qty_done
                                elif order.picking_id.picking_type_id.code == "outgoing":
                                    sale_qty_open += order.qty_done
                                elif order.picking_id.picking_type_id.code == "internal":
                                    if order.location_id.id == self.sh_location_id.id:
                                        transfer += order.qty_done
                                    elif order.location_dest_id.id == self.sh_location_id.id:
                                        transfer -= order.qty_done
                            if self.sh_location_id.usage == 'inventory':
                                open_stock = onhand-purchase_qty_open+sale_qty_open - \
                                    stock_adjustment_negative_location_open + \
                                    stock_adjustment_positive_location_open+scrap_qty+transfer-scrap_stock_qty
                            else:
                                open_stock = onhand-purchase_qty_open+sale_qty_open - \
                                    positive_qty_open+negative_qty_open+scrap_qty+transfer-scrap_stock_qty
                        else:
                            if self.sh_location_id.usage == 'inventory':
                                open_stock = onhand-stock_adjustment_negative_location_open +\
                                    stock_adjustment_positive_location_open+scrap_qty+transfer-scrap_stock_qty
                            else:
                                open_stock = onhand-positive_qty_open + \
                                    negative_qty_open+scrap_qty+transfer-scrap_stock_qty

                        # Display Movement of Product in Stock (Sale , Purhcase , Internal Transfer , Adjustment , Scrap)

                        stock_move = self.env['stock.move.line'].sudo().search(
                            [('product_id', '=', product.id), ('date', '>=', self.sh_from_date), ('date', '<=', self.sh_to_date), ('state', '=', 'done'), ('company_id', '=', self.sh_company_id.id), '|', ('location_id', '=', self.sh_location_id.id), ('location_dest_id', '=', self.sh_location_id.id)], order='date asc')
                        if stock_move:
                            for move in stock_move:
                                in_qty = 0.0
                                out_qty = 0.0
                                move_date = move.date
                                balance = 0.0
                                origin = move.origin
                                if not move.origin and move.picking_code:
                                    origin = move.reference
                                elif not move.origin and not move.picking_code:
                                    origin = 'Inventory Adjustment'
                                if move.location_id.id == self.sh_location_id.id:
                                    total_out_qty += move.qty_done
                                    out_qty = move.qty_done
                                elif move.location_dest_id.id == self.sh_location_id.id:
                                    total_in_qty += move.qty_done
                                    in_qty = move.qty_done
                                lines_list.append(
                                    [move_date.date(), origin, in_qty, out_qty, balance])
                            for index in range(0, len(lines_list)):
                                if lines_list[index-1]:
                                    lines_list[index][4] = lines_list[index-1][4] + \
                                        lines_list[index][2] - \
                                        lines_list[index][3]
                                else:
                                    lines_list[index][4] = lines_list[index][2] - \
                                        lines_list[index][3]
                                if index == 0:
                                    lines_list[0][4] += open_stock
                        if len(lines_list) < 1:
                            close_stock = open_stock
                        else:
                            close_stock = lines_list[-1][-1]
                        product_dict[category.display_name].append(
                            product.display_name)
                        stock_card_dict[category.display_name][product.display_name] = {
                            'open_stock': open_stock, 'lines': lines_list, 'total': ['', '', total_in_qty, total_out_qty, close_stock]}
                if len(product_dict[category.display_name]) > 0:
                    category_list.append(category.display_name)

        # Prepare dictionary Product wise

        elif self.sh_select_product_cat == 'product':
            product_list = []
            if self.sh_product_ids:
                sh_products = self.env['product.product'].sudo().search(
                    [('id', 'in', self.sh_product_ids.ids)])
            else:
                sh_products_get = self.env['stock.quant'].sudo().search(
                    [('location_id', '=', self.sh_location_id.id)])
                sh_products_get = sh_products_get.mapped('product_id')
                sh_products = self.env['product.product'].sudo().search(
                    [('id', 'in', sh_products_get.ids), ('type', '=', 'consu'), '|', ('company_id', '=', self.sh_company_id.id), ('company_id', '=', False)])
            if sh_products:
                sh_current_date = date.today()
                for product in sh_products:
                    move_date = False
                    origin = False
                    in_qty = 0.0
                    out_qty = 0.0
                    negative_qty_open = 0.0
                    positive_qty_open = 0.0
                    purchase_qty_open = 0.0
                    sale_qty_open = 0.0
                    open_stock = 0.0
                    lines_list = []
                    total_out_qty = 0.0
                    total_in_qty = 0.0
                    close_stock = 0.0
                    scrap_qty = 0.0
                    transfer = 0.0
                    onhand = 0.0
                    scrap_stock_qty = 0.0
                    # Calculate Opeing Balance

                    stock_adjustment_negative_open = self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'internal'), ('location_dest_id.usage', '=', 'inventory'), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)])
                    stock_adjustment_positive_open = self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'inventory'), ('location_dest_id.usage', '=', 'internal'), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_dest_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)])
                    stock_adjustment_negative_location_open = sum(self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'internal'), ('location_dest_id.usage', '=', 'inventory'), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_dest_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)]).mapped('product_uom_qty'))
                    stock_adjustment_positive_location_open = sum(self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'inventory'), ('location_dest_id.usage', '=', 'internal'), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)]).mapped('product_uom_qty'))
                    for adjustment in stock_adjustment_negative_open:
                        negative_qty_open += adjustment.product_uom_qty
                    for adjustment in stock_adjustment_positive_open:
                        positive_qty_open += adjustment.product_uom_qty
                    stock_move_sale = self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', False), ('company_id', '=', self.sh_company_id.id)])
                    sale_order_domain_open = [

                        ('date', '>=', self.sh_from_date),
                        ('date', '<=', sh_current_date),
                        ('product_id', '=', product.id),
                        ('state', '=', 'done'),
                        ('move_id', 'in', stock_move_sale.ids),
                        ('company_id', '=', self.sh_company_id.id),
                        '|',
                        ('location_id', '=', self.sh_location_id.id),
                        ('location_dest_id', '=', self.sh_location_id.id)
                    ]
                    sale_stock_order_open = self.env['stock.move.line'].sudo().search(
                        sale_order_domain_open)

                    scrap_stock = self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', True), ('location_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)])
                    if scrap_stock:
                        for scrap in scrap_stock:
                            scrap_qty += scrap.product_uom_qty
                    scrap_stock_minus = self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', self.sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', True), ('location_dest_id', '=', self.sh_location_id.id), ('company_id', '=', self.sh_company_id.id)])
                    if scrap_stock_minus:
                        for scrap in scrap_stock_minus:
                            scrap_stock_qty += scrap.product_uom_qty
                    product_onhand = self.env['stock.quant'].sudo().search(
                        [('location_id', '=', self.sh_location_id.id), ('product_id', '=', product.id)], limit=1)
                    if product_onhand:
                        onhand = product_onhand.quantity
                    if sale_stock_order_open:
                        for order in sale_stock_order_open:
                            if order.picking_id.picking_type_id.code == "incoming":
                                purchase_qty_open += order.qty_done
                            elif order.picking_id.picking_type_id.code == "outgoing":
                                sale_qty_open += order.qty_done
                            elif order.picking_id.picking_type_id.code == "internal":
                                if order.location_id.id == self.sh_location_id.id:
                                    transfer += order.qty_done
                                elif order.location_dest_id.id == self.sh_location_id.id:
                                    transfer -= order.qty_done
                        if self.sh_location_id.usage == 'inventory':
                            open_stock = onhand-purchase_qty_open+sale_qty_open - \
                                stock_adjustment_negative_location_open + \
                                stock_adjustment_positive_location_open+scrap_qty+transfer-scrap_stock_qty
                        else:
                            open_stock = onhand-purchase_qty_open+sale_qty_open - \
                                positive_qty_open+negative_qty_open+scrap_qty+transfer-scrap_stock_qty
                    else:
                        if self.sh_location_id.usage == 'inventory':
                            open_stock = onhand-stock_adjustment_negative_location_open +\
                                stock_adjustment_positive_location_open+scrap_qty+transfer-scrap_stock_qty
                        else:
                            open_stock = onhand-positive_qty_open + \
                                negative_qty_open+scrap_qty+transfer-scrap_stock_qty

                    # Display Movement of Product in Stock (Sale , Purhcase , Internal Transfer , Adjustment , Scrap)

                    stock_move = self.env['stock.move.line'].sudo().search(
                        [('product_id', '=', product.id),
                         ('date', '>=', self.sh_from_date),
                         ('date', '<=', self.sh_to_date),
                         ('state', '=', 'done'),
                         ('company_id', '=', self.sh_company_id.id),
                         '|',
                         ('location_id', '=', self.sh_location_id.id),
                         ('location_dest_id', '=', self.sh_location_id.id)
                         ], order='date asc')
                    if stock_move:
                        for move in stock_move:
                            in_qty = 0.0
                            out_qty = 0.0
                            move_date = move.date
                            balance = 0.0
                            origin = move.origin
                            if not move.origin and move.picking_code:
                                origin = move.reference
                            elif not move.origin and not move.picking_code:
                                origin = 'Inventory Adjustment'
                            if move.location_id.id == self.sh_location_id.id:
                                total_out_qty += move.qty_done
                                out_qty = move.qty_done
                            elif move.location_dest_id.id == self.sh_location_id.id:
                                total_in_qty += move.qty_done
                                in_qty = move.qty_done
                            lines_list.append(
                                [move_date.date(), origin, in_qty, out_qty, balance])
                        for index in range(0, len(lines_list)):
                            if lines_list[index-1]:
                                lines_list[index][4] = lines_list[index-1][4] + \
                                    lines_list[index][2]-lines_list[index][3]
                            else:
                                lines_list[index][4] = lines_list[index][2] - \
                                    lines_list[index][3]
                            if index == 0:
                                lines_list[0][4] += open_stock
                    if len(lines_list) < 1:
                        close_stock = open_stock
                    else:
                        close_stock = lines_list[-1][-1]
                    product_list.append(product.display_name)
                    stock_card_dict[product.display_name] = {'open_stock': open_stock, 'lines': lines_list, 'total': [
                        '', '', total_in_qty, total_out_qty, close_stock]}

        ############################## XLS REPORT ###################################
        # ============================
        # Get Value
        # ============================

        workbook = xlwt.Workbook()
        heading_font_with_background = xlwt.easyxf(
            'font:height 240,bold True;align: vert center;align: horiz center;pattern: pattern solid,fore_colour gray25;')
        heading_font = xlwt.easyxf(
            'font:height 210,bold True;align: vert center;align: horiz center;')
        product_font = xlwt.easyxf(
            'font:bold True,color black;align: horiz center;align: vert center;pattern:pattern solid,fore_colour tan;')
        category_font = xlwt.easyxf(
            'font:height 220,bold True,color black;align: horiz center;align: vert center;pattern:pattern solid,fore_colour aqua;')
        normal_text = xlwt.easyxf(
            'font:bold False,color black;align: horiz center;align: vert center;')
        bold_text = xlwt.easyxf(
            'font:bold True,color black;align: horiz center;align: vert center;')
        worksheet = workbook.add_sheet(
            'STOCK CARD REPORT', heading_font_with_background)

        worksheet.col(0).width = 5000
        worksheet.col(1).width = 10000
        worksheet.col(2).width = 5000
        worksheet.col(3).width = 5000
        worksheet.col(4).width = 5000
        worksheet.col(5).width = 5000
        worksheet.col(6).width = 6000
        worksheet.col(7).width = 6000
        worksheet.write_merge(1, 1, 0, 4, 'STOCK CARD REPORT',
                              heading_font_with_background)
        worksheet.write_merge(
            3, 3, 0, 0, 'Warehouse',
            heading_font_with_background)
        worksheet.write_merge(
            3, 3, 1, 1, 'Location',
            heading_font_with_background)
        worksheet.write_merge(
            3, 3, 2, 3, 'Date',
            heading_font_with_background)
        worksheet.write_merge(
            3, 3, 4, 4, 'Generated BY ',
            heading_font_with_background)
        worksheet.write_merge(
            4, 4, 0, 0, self.sh_warehouse_id.name,
            heading_font)
        worksheet.write_merge(
            4, 4, 1, 1, self.sh_location_id.complete_name,
            heading_font)
        worksheet.write_merge(
            4, 4, 2, 3, str(self.sh_from_date)+" To "+str(self.sh_to_date),
            heading_font)
        worksheet.write_merge(
            4, 4, 4, 4, user.name,
            heading_font)

        worksheet.write_merge(6, 6, 0, 0, 'Date', heading_font_with_background)
        worksheet.write_merge(6, 6, 1, 1, 'Origin',
                              heading_font_with_background)
        worksheet.write_merge(6, 6, 2, 2, 'In Quantity',
                              heading_font_with_background)
        worksheet.write_merge(6, 6, 3, 3, 'Out Quantity',
                              heading_font_with_background)
        worksheet.write_merge(6, 6, 4, 4, 'Balance',
                              heading_font_with_background)

        # Print category wise xls report

        if stock_card_dict:
            if self.sh_select_product_cat == 'category':
                line_var = 8
                for category in category_list:
                    worksheet.write_merge(
                        line_var, line_var, 0, 4, category, category_font)
                    line_var += 2
                    for product in product_dict[category]:
                        worksheet.write_merge(
                            line_var, line_var, 0, 4, product, product_font)
                        line_var += 1
                        worksheet.write_merge(
                            line_var, line_var, 0, 2, 'Opening Balance', bold_text)
                        worksheet.write_merge(
                            line_var, line_var, 4, 4, stock_card_dict[category][product]['open_stock'], bold_text)
                        line_var += 1
                        for line in stock_card_dict[category][product]['lines']:
                            worksheet.write_merge(
                                line_var, line_var, 0, 0, str(line[0]), normal_text)
                            worksheet.write_merge(
                                line_var, line_var, 1, 1, line[1], normal_text)
                            worksheet.write_merge(
                                line_var, line_var, 2, 2, line[2], normal_text)
                            worksheet.write_merge(
                                line_var, line_var, 3, 3, line[3], normal_text)
                            worksheet.write_merge(
                                line_var, line_var, 4, 4, line[4], normal_text)
                            line_var += 1
                        worksheet.write_merge(
                            line_var, line_var, 1, 1, 'TOTAL', bold_text)
                        worksheet.write_merge(
                            line_var, line_var, 2, 2, stock_card_dict[category][product]['total'][2], bold_text)
                        worksheet.write_merge(
                            line_var, line_var, 3, 3, stock_card_dict[category][product]['total'][3], bold_text)
                        worksheet.write_merge(
                            line_var, line_var, 4, 4, stock_card_dict[category][product]['total'][4], bold_text)
                        line_var += 2

            # Print Product wise xls report

            elif self.sh_select_product_cat == 'product' and product_list:
                line_var = 7
                for product in product_list:
                    worksheet.write_merge(
                        line_var, line_var, 0, 4, product, product_font)
                    line_var += 1
                    worksheet.write_merge(
                        line_var, line_var, 0, 2, 'Opening Balance', bold_text)
                    worksheet.write_merge(
                        line_var, line_var, 4, 4, stock_card_dict[product]['open_stock'], bold_text)
                    line_var += 1
                    for line in stock_card_dict[product]['lines']:
                        worksheet.write_merge(
                            line_var, line_var, 0, 0, str(line[0]), normal_text)
                        worksheet.write_merge(
                            line_var, line_var, 1, 1, line[1], normal_text)
                        worksheet.write_merge(
                            line_var, line_var, 2, 2, line[2], normal_text)
                        worksheet.write_merge(
                            line_var, line_var, 3, 3, line[3], normal_text)
                        worksheet.write_merge(
                            line_var, line_var, 4, 4, line[4], normal_text)
                        line_var += 1
                    worksheet.write_merge(
                        line_var, line_var, 1, 1, 'TOTAL', bold_text)
                    worksheet.write_merge(
                        line_var, line_var, 2, 2, stock_card_dict[product]['total'][2], bold_text)
                    worksheet.write_merge(
                        line_var, line_var, 3, 3, stock_card_dict[product]['total'][3], bold_text)
                    worksheet.write_merge(
                        line_var, line_var, 4, 4, stock_card_dict[product]['total'][4], bold_text)
                    line_var += 2
        
        else:
            raise UserError(_('There is no data in between these days.....'))

        fp = io.BytesIO()
        workbook.save(fp)
        data = base64.encodebytes(fp.getvalue())
        IrAttachment = self.env['ir.attachment']
        attachment_vals = {
            "name": "STOCK_CARD_REPORT.xls",
            "res_model": "ir.ui.view",
            "type": "binary",
            "datas": data,
            "public": True,
        }
        fp.close()

        attachment = IrAttachment.search([('name', '=', 'STOCK_CARD_REPORT'),
                                          ('type', '=', 'binary'),
                                          ('res_model', '=', 'ir.ui.view')],
                                         limit=1)
        if attachment:
            attachment.write(attachment_vals)
        else:
            attachment = IrAttachment.create(attachment_vals)
        # TODO: make user error here
        if not attachment:
            raise UserError('There is no attachments...')

        url = "/web/content/" + str(attachment.id) + "?download=true"
        return {
            'type': 'ir.actions.act_url',
            'url': url,
            'target': 'new',
        }
