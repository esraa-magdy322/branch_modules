# -*- coding: utf-8 -*-
# Part of Softhealer Technologies.

from odoo import models, api,_
from datetime import date, datetime
from odoo.exceptions import UserError

class StockCardReport(models.AbstractModel):
    _name = 'report.sh_stock_card_report.sh_inventory_card_report'
    _description = 'Stock Card Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        ''' Prepare values for print stock card report'''
        data = dict(data or {})

        # Getting Value form wizard

        sh_from_date = datetime.strptime(
            data['sh_from_date'], '%Y-%m-%d').date()
        sh_to_date = datetime.strptime(
            data['sh_to_date'], '%Y-%m-%d').date()

        sh_company_id = self.env['res.company'].sudo().search(
            [('id', '=', data.get('sh_company_id')[0])])
        sh_warehouse_id = self.env['stock.warehouse'].sudo().search(
            [('id', '=', data.get('sh_warehouse_id')[0])])
        sh_location_id = self.env['stock.location'].sudo().search(
            [('id', '=', data.get('sh_location_id')[0])])
        sh_current_date = date.today()
        sh_category_ids = data.get('sh_category_ids')
        sh_product_ids = data.get('sh_product_ids')
        sh_select_product_cat = data.get('sh_select_product_cat')
        user = self.env.user
        category_list = []
        product_dict = {}
        stock_card_dict = {}
        product_list = []

        # Prepare dictionary category wise
        if sh_select_product_cat == 'category':

            if len(sh_category_ids) > 0:
                sh_category = self.env['product.category'].sudo().search(
                    [('id', 'in', sh_category_ids)])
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
                            [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'internal'), ('location_dest_id.usage', '=', 'inventory'), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('company_id', '=', sh_company_id.id), ('location_id', '=', sh_location_id.id)])
                        stock_adjustment_positive_open = self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'inventory'), ('location_dest_id.usage', '=', 'internal'), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('company_id', '=', sh_company_id.id), ('location_dest_id', '=', sh_location_id.id)])
                        stock_adjustment_negative_location_open = sum(self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'internal'), ('location_dest_id.usage', '=', 'inventory'), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_dest_id', '=', sh_location_id.id), ('company_id', '=', sh_company_id.id)]).mapped('product_uom_qty'))
                        stock_adjustment_positive_location_open = sum(self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'inventory'), ('location_dest_id.usage', '=', 'internal'), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_id', '=', sh_location_id.id), ('company_id', '=', sh_company_id.id)]).mapped('product_uom_qty'))
                        for adjustment in stock_adjustment_negative_open:
                            negative_qty_open += adjustment.product_uom_qty
                        for adjustment in stock_adjustment_positive_open:
                            positive_qty_open += adjustment.product_uom_qty
                        stock_move_sale = self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', False)])
                        sale_order_domain_open = [
                            ('date', '>=', sh_from_date),
                            ('date', '<=', sh_current_date),
                            ('product_id', '=', product.id),
                            ('state', '=', 'done'),
                            ('move_id', 'in', stock_move_sale.ids),
                            ('company_id', '=', sh_company_id.id),
                            '|',
                            ('location_id', '=', sh_location_id.id),
                            ('location_dest_id', '=', sh_location_id.id)
                        ]
                        sale_stock_order_open = self.env['stock.move.line'].sudo().search(
                            sale_order_domain_open)
                        scrap_stock = self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', True), ('company_id', '=', sh_company_id.id), ('location_id', '=', sh_location_id.id)])
                        if scrap_stock:
                            for scrap in scrap_stock:
                                scrap_qty += scrap.product_uom_qty
                        product_onhand = self.env['stock.quant'].sudo().search(
                            [('location_id', '=', sh_location_id.id), ('product_id', '=', product.id)], limit=1)
                        if product_onhand:
                            onhand = product_onhand.quantity
                        scrap_stock_minus = self.env['stock.move'].sudo().search(
                            [('product_id', '=', product.id), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', True), ('location_dest_id', '=', sh_location_id.id), ('company_id', '=', sh_company_id.id)])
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
                                    if order.location_id.id == sh_location_id.id:
                                        transfer += order.qty_done
                                    elif order.location_dest_id.id == sh_location_id.id:
                                        transfer -= order.qty_done
                            if sh_location_id.usage == 'inventory':
                                open_stock = onhand-purchase_qty_open+sale_qty_open - \
                                    stock_adjustment_negative_location_open + \
                                    stock_adjustment_positive_location_open+scrap_qty+transfer-scrap_stock_qty
                            else:
                                open_stock = onhand-purchase_qty_open+sale_qty_open - \
                                    positive_qty_open+negative_qty_open+scrap_qty+transfer-scrap_stock_qty
                        else:
                            if sh_location_id.usage == 'inventory':
                                open_stock = onhand-stock_adjustment_negative_location_open +\
                                    stock_adjustment_positive_location_open+scrap_qty+transfer-scrap_stock_qty
                            else:
                                open_stock = onhand-positive_qty_open + \
                                    negative_qty_open+scrap_qty+transfer-scrap_stock_qty

                        # Display Movement of Product in Stock (Sale , Purhcase , Internal Transfer , Adjustment , Scrap)

                        stock_move = self.env['stock.move.line'].sudo().search(
                            [('product_id', '=', product.id), ('date', '>=', sh_from_date), ('date', '<=', sh_to_date), ('state', '=', 'done'), ('company_id', '=', sh_company_id.id), '|', ('location_id', '=', sh_location_id.id), ('location_dest_id', '=', sh_location_id.id)], order='date asc')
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
                                if move.location_id.id == sh_location_id.id:
                                    total_out_qty += move.qty_done
                                    out_qty = move.qty_done
                                elif move.location_dest_id.id == sh_location_id.id:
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
                            'open_stock': open_stock, 'lines': lines_list, 'total': ['', 'TOTAL', total_in_qty, total_out_qty, close_stock]}
                if len(product_dict[category.display_name]) > 0:
                    category_list.append(category.display_name)

        # Prepare dictionary Product wise

        elif sh_select_product_cat == 'product':

            if sh_product_ids:
                sh_products = self.env['product.product'].sudo().search(
                    [('id', 'in', sh_product_ids), ('type', '=', 'consu')])
            else:
                sh_products_get = self.env['stock.quant'].sudo().search(
                    [('location_id', '=', sh_location_id.id)])
                sh_products_get = sh_products_get.mapped('product_id')
                sh_products = self.env['product.product'].sudo().search(
                    [('id', 'in', sh_products_get.ids), ('type', '=', 'consu'), '|', ('company_id', '=', sh_company_id.id), ('company_id', '=', False)])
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
                        [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'internal'), ('location_dest_id.usage', '=', 'inventory'), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_id', '=', sh_location_id.id), ('company_id', '=', sh_company_id.id)])
                    stock_adjustment_positive_open = self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'inventory'), ('location_dest_id.usage', '=', 'internal'), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_dest_id', '=', sh_location_id.id), ('company_id', '=', sh_company_id.id)])
                    stock_adjustment_negative_location_open = sum(self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'internal'), ('location_dest_id.usage', '=', 'inventory'), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_dest_id', '=', sh_location_id.id), ('company_id', '=', sh_company_id.id)]).mapped('product_uom_qty'))
                    stock_adjustment_positive_location_open = sum(self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('is_inventory', '=', True), ('state', '=', 'done'), ('picking_id', '=', False), ('location_id.usage', '=', 'inventory'), ('location_dest_id.usage', '=', 'internal'), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('scrapped', '=', False), ('location_id', '=', sh_location_id.id), ('company_id', '=', sh_company_id.id)]).mapped('product_uom_qty'))
                    for adjustment in stock_adjustment_negative_open:
                        negative_qty_open += adjustment.product_uom_qty
                    for adjustment in stock_adjustment_positive_open:
                        positive_qty_open += adjustment.product_uom_qty
                    stock_move_sale = self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', False), ('company_id', '=', sh_company_id.id)])
                    sale_order_domain_open = [

                        ('date', '>=', sh_from_date),
                        ('date', '<=', sh_current_date),
                        ('product_id', '=', product.id),
                        ('state', '=', 'done'),
                        ('company_id', '=', sh_company_id.id),
                        ('move_id', 'in', stock_move_sale.ids),
                        '|',
                        ('location_id', '=', sh_location_id.id),
                        ('location_dest_id', '=', sh_location_id.id)
                    ]
                    sale_stock_order_open = self.env['stock.move.line'].sudo().search(
                        sale_order_domain_open)

                    scrap_stock = self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', True), ('company_id', '=', sh_company_id.id), ('location_id', '=', sh_location_id.id)])
                    if scrap_stock:
                        for scrap in scrap_stock:
                            scrap_qty += scrap.product_uom_qty
                    product_onhand = self.env['stock.quant'].sudo().search(
                        [('location_id', '=', sh_location_id.id), ('product_id', '=', product.id)], limit=1)
                    if product_onhand:
                        onhand = product_onhand.quantity
                    scrap_stock_minus = self.env['stock.move'].sudo().search(
                        [('product_id', '=', product.id), ('date', '>=', sh_from_date), ('date', '<=', sh_current_date), ('state', '=', 'done'), ('scrapped', '=', True), ('location_dest_id', '=', sh_location_id.id), ('company_id', '=', sh_company_id.id)])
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
                                if order.location_id.id == sh_location_id.id:
                                    transfer += order.qty_done
                                elif order.location_dest_id.id == sh_location_id.id:
                                    transfer -= order.qty_done
                        if sh_location_id.usage == 'inventory':
                            open_stock = onhand-purchase_qty_open+sale_qty_open - \
                                stock_adjustment_negative_location_open + \
                                stock_adjustment_positive_location_open+scrap_qty+transfer-scrap_stock_qty
                        else:
                            open_stock = onhand-purchase_qty_open+sale_qty_open - \
                                positive_qty_open+negative_qty_open+scrap_qty+transfer-scrap_stock_qty
                    else:
                        if sh_location_id.usage == 'inventory':
                            open_stock = onhand-stock_adjustment_negative_location_open +\
                                stock_adjustment_positive_location_open+scrap_qty+transfer-scrap_stock_qty
                        else:
                            open_stock = onhand-positive_qty_open + \
                                negative_qty_open+scrap_qty+transfer-scrap_stock_qty

                    # Display Movement of Product in Stock (Sale , Purhcase , Internal Transfer , Adjustment , Scrap)

                    stock_move = self.env['stock.move.line'].sudo().search(
                        [('product_id', '=', product.id),
                         ('date', '>=', sh_from_date),
                         ('date', '<=', sh_to_date),
                         ('state', '=', 'done'),
                         ('company_id', '=', sh_company_id.id),
                         '|',
                         ('location_id', '=', sh_location_id.id),
                         ('location_dest_id', '=', sh_location_id.id)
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
                            if move.location_id.id == sh_location_id.id:
                                total_out_qty += move.qty_done
                                out_qty = move.qty_done
                            elif move.location_dest_id.id == sh_location_id.id:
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
                        '', 'TOTAL', total_in_qty, total_out_qty, close_stock]}

        # Return Preparing values
        if stock_card_dict:
            return{
                'sh_from_date': sh_from_date,
                'sh_to_date': sh_to_date,
                'product_list': product_list,
                'product_dict': product_dict,
                'stock_card_dict': stock_card_dict,
                'sh_warehouse_id': sh_warehouse_id.name,
                'sh_location_id': sh_location_id.complete_name,
                'user_name': user.name,
                'category_list': category_list,
                'sh_select_product_cat': sh_select_product_cat,
            }
        else:
            raise UserError(_('There is no data in between these days.....'))
