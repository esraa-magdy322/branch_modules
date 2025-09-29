# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
import base64
from io import BytesIO
from odoo.exceptions import UserError
from .num_to_text_ar import amount_to_text_arabic

class ExtendSaleOrder(models.Model):
    _inherit = "sale.order"

    def _convert_num_to_text(self, amount):
        return amount_to_text_arabic(abs(amount), 'SAR')

class ExtendSaleOrderLine(models.Model):
    _inherit = "sale.order.line"
    
    product_uom_qty = fields.Float(string='Quantity', digits='Fomco Quantity', required=True, default=1.0)

class ExtendStockMove(models.Model):
    _inherit = "stock.move"
    
    product_uom_qty = fields.Float(
        'Demand',
        digits='Fomco Quantity',
        default=1.0, required=True, states={'done': [('readonly', True)]},
        help="This is the quantity of products from an inventory "
             "point of view. For moves in the state 'done', this is the "
             "quantity of products that were actually moved. For other "
             "moves, this is the quantity of product that is planned to "
             "be moved. Lowering this quantity does not generate a "
             "backorder. Changing this quantity on assigned moves affects "
             "the product reservation, and should be done with care.")

class ExtendAccountMoveLine(models.Model):
    _inherit = "account.move.line"

    purchase_order_val = fields.Many2one(related='move_id.stock_move_id.purchase_line_id.order_id',string='PO No.')
    quantity = fields.Float(string='Quantity',
        default=1.0, digits='Fomco Quantity',
        help="The optional quantity expressed by this line, eg: number of product sold. "
             "The quantity is not a legal requirement but is very useful for some reports.")
