from odoo import models, fields, api ,_
from odoo.tools.float_utils import float_compare, float_is_zero
from odoo.exceptions import UserError, ValidationError


class StockPickingInh(models.Model):
    _inherit = 'stock.picking'

    def action_equal_demand_done(self):
        for rec in self:
            for move in rec.move_ids_without_package:
                # First try to create move lines if they don't exist
                if not move.move_line_ids:
                    move._action_assign()
                
                # If we now have move lines (either existing or newly created)
                if move.move_line_ids:
                    total_qty = move.product_uom_qty
                    line_count = len(move.move_line_ids)
                    
                    # If we have multiple lines, distribute the quantity
                    if line_count > 1:
                        # Distribute evenly among lines
                        qty_per_line = total_qty / line_count
                        for move_line in move.move_line_ids:
                            move_line.quantity = qty_per_line
                    # If only one line, set the full quantity
                    elif line_count == 1:
                        move.move_line_ids[0].quantity = total_qty
