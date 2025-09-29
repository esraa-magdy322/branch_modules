from odoo import models, fields, api ,_
from odoo.tools.float_utils import float_compare, float_is_zero
from odoo.exceptions import UserError, ValidationError


class StockPickingTypeInh(models.Model):
    _inherit = 'stock.picking.type'

    no_backorder = fields.Boolean('No Backorder')

class StockPickingInh(models.Model):
    _inherit = 'stock.picking'



    hide_validate = fields.Boolean(compute='hide_validate_btn')
    no_backorder = fields.Boolean(related= 'picking_type_id.no_backorder')

    # ckeck_equals = fields.Boolean(compute='check_demand_done')

    # def check_demand_done(self):
    #     for rec in self:
    #         for line in rec.move_ids_without_package:
    #               if  line.quantity_done == line.product_uom_qty :
    #                   rec.ckeck_equals = True
    #               else:
    #                   rec.ckeck_equals = False

    def hide_validate_btn(self):
        for rec in self:
            if rec.no_backorder and rec.show_check_availability :
                rec.hide_validate = True
            else:
                rec.hide_validate = False
