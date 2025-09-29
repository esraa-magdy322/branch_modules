# -*- coding: utf-8 -*-
from odoo import api, fields, models, _
from odoo.tools.float_utils import float_compare, float_is_zero, float_round


class ExtendStockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    def _get_aggregated_product_quantities(self, **kwargs):
        """ Returns a dictionary of products (key = id+name+description+uom) and corresponding values of interest.

        Allows aggregation of data across separate move lines for the same product. This is expected to be useful
        in things such as delivery reports. Dict key is made as a combination of values we expect to want to group
        the products by (i.e. so data is not lost). This function purposely ignores lots/SNs because these are
        expected to already be properly grouped by line.

        returns: dictionary {product_id+name+description+uom: {product, name, description, quantity, product_uom}, ...}
        """
        aggregated_move_lines = {}

        def get_aggregated_properties(move_line=False, move=False):
            move = move or move_line.move_id
            uom = move.product_uom or move_line.product_uom_id
            name = move.product_id.display_name
            description = move.description_picking
            if description == name or description == move.product_id.name:
                description = False
            product = move.product_id
            line_key = f'{product.id}_{product.display_name}_{description or ""}_{uom.id}'
            return (line_key, name, description, uom)

        # Loops to get backorders, backorders' backorders, and so and so...
        backorders = self.env['stock.picking']
        pickings = self.picking_id
        while pickings.backorder_ids:
            backorders |= pickings.backorder_ids
            pickings = pickings.backorder_ids

        for move_line in self:
            if kwargs.get('except_package') and move_line.result_package_id:
                continue
            line_key, name, description, uom = get_aggregated_properties(
                move_line=move_line)

            quantity = move_line.product_uom_id._compute_quantity(
                move_line.quantity, uom)
            if line_key not in aggregated_move_lines:
                qty_ordered = None
                if backorders and not kwargs.get('strict'):
                    qty_ordered = move_line.move_id.product_uom_qty
                    # Filters on the aggregation key (product, description and uom) to add the
                    # quantities delayed to backorders to retrieve the original ordered qty.
                    following_move_lines = backorders.move_line_ids.filtered(
                        lambda ml: get_aggregated_properties(
                            move=ml.move_id)[0] == line_key
                    )
                    qty_ordered += sum(following_move_lines.move_id.mapped('product_uom_qty'))
                    # Remove the done quantities of the other move lines of the stock move
                    previous_move_lines = move_line.move_id.move_line_ids.filtered(
                        lambda ml: get_aggregated_properties(move=ml.move_id)[
                            0] == line_key and ml.id != move_line.id
                    )
                    qty_ordered -= sum(map(lambda m: m.product_uom_id._compute_quantity(
                        m.quantity, uom), previous_move_lines))
                    
                aggregated_move_lines[line_key] = {'name': name,
                                                   'description': description,
                                                   'quantity': quantity,
                                                   'qty_ordered': qty_ordered or quantity,
                                                   'product_uom': uom,
                                                   'product_uom_rec': uom,
                                                   'packaging': move_line.move_id.product_packaging_id or self.env['product.packaging'],
                                                   'catalogue_no': move_line.move_id.catalogue_no if hasattr(move_line.move_id, 'catalogue_no') else False,
                                                   'length_sponge': move_line.move_id.length_sponge if hasattr(move_line.move_id, 'length_sponge') else 0,
                                                   'width_sponge': move_line.move_id.width_sponge if hasattr(move_line.move_id, 'width_sponge') else 0,
                                                   'height_sponge': move_line.move_id.height_sponge if hasattr(move_line.move_id, 'height_sponge') else 0,
                                                   'units_qty': move_line.move_id.units_qty if hasattr(move_line.move_id, 'units_qty') else 1,
                                                   'product_cloth': move_line.move_id.product_cloth if hasattr(move_line.move_id, 'product_cloth') else False,
                                                   'product_color': move_line.move_id.product_color if hasattr(move_line.move_id, 'product_color') else False,
                                                   'product_pin': move_line.move_id.product_pin if hasattr(move_line.move_id, 'product_pin') else False,
                                                   'dimensions_furniture': move_line.move_id.dimensions_furniture if hasattr(move_line.move_id, 'dimensions_furniture') else False,
                                                   'note': move_line.note if hasattr(move_line, 'note') else False,
                                                   'product': move_line.product_id,
                                                   'bom': False  # Adding bom key for Odoo 18 MRP compatibility
                                                  }
                
            else:
                aggregated_move_lines[line_key]['qty_ordered'] += quantity
                aggregated_move_lines[line_key]['quantity'] += quantity

        # Does the same for empty move line to retrieve the ordered qty. for partially done moves
        # (as they are splitted when the transfer is done and empty moves don't have move lines).
        if kwargs.get('strict'):
            return aggregated_move_lines
            
        pickings = (self.picking_id | backorders)
        for empty_move in pickings.move_ids:
            if not (empty_move.state == "cancel" and empty_move.product_uom_qty
                    and float_is_zero(empty_move.quantity, precision_rounding=empty_move.product_uom.rounding)):
                continue
                
            line_key, name, description, uom = get_aggregated_properties(
                move=empty_move)

            if line_key not in aggregated_move_lines:
                qty_ordered = empty_move.product_uom_qty
                aggregated_move_lines[line_key] = {
                    'name': name,
                    'description': description,
                    'quantity': 0.0,
                    'qty_ordered': qty_ordered,
                    'product_uom': uom,
                    'product_uom_rec': uom,
                    'packaging': empty_move.product_packaging_id or self.env['product.packaging'],
                    'catalogue_no': move_line.catalogue_no if hasattr(move_line, 'catalogue_no') else False,
                    'length_sponge': move_line.length_sponge if hasattr(move_line, 'length_sponge') else 0,
                    'width_sponge': move_line.width_sponge if hasattr(move_line, 'width_sponge') else 0,
                    'height_sponge': move_line.height_sponge if hasattr(move_line, 'height_sponge') else 0,
                    'units_qty': move_line.units_qty if hasattr(move_line, 'units_qty') else 1,
                    'product_cloth': move_line.product_cloth if hasattr(move_line, 'product_cloth') else False,
                    'product_color': move_line.product_color if hasattr(move_line, 'product_color') else False,
                    'product_pin': move_line.product_pin if hasattr(move_line, 'product_pin') else False,
                    'dimensions_furniture': move_line.dimensions_furniture if hasattr(move_line, 'dimensions_furniture') else False,
                    'note': move_line.note if hasattr(move_line, 'note') else False,
                    'product': empty_move.product_id,
                    'bom': False  # Adding bom key for Odoo 18 MRP compatibility
                }
            else:
                aggregated_move_lines[line_key]['qty_ordered'] += empty_move.product_uom_qty

        return aggregated_move_lines