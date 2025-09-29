from odoo import api, fields, models, _
from odoo.exceptions import UserError
from odoo.tools import float_is_zero, float_repr, float_round, float_compare
from odoo.exceptions import ValidationError
from collections import defaultdict


class ProductProductInherit(models.Model):
    _inherit = 'product.product'

    def _run_fifo_vacuum(self, company=None):
        """Compensate layer valued at an estimated price with the price of future receipts
        if any. If the estimated price is equals to the real price, no layer is created but
        the original layer is marked as compensated.

        :param company: recordset of `res.company` to limit the execution of the vacuum
        """
        # Skip processing if the recordset is empty (Odoo 18 compatibility)
        if not self:
            return super(ProductProductInherit, self)._run_fifo_vacuum(company=company)
            
        # Process each product individually to avoid singleton errors
        results = []
        for product in self:
            try:
                if company is None:
                    company = self.env.company
                    
                # Find all negative stock valuation layers for this product
                svls_to_vacuum = self.env['stock.valuation.layer'].sudo().search([
                    ('product_id', '=', product.id),
                    ('remaining_qty', '<', 0),
                    ('stock_move_id', '!=', False),
                    ('company_id', '=', company.id),
                ], order='create_date, id')
                
                if not svls_to_vacuum:
                    results.append(True)
                    continue

                as_svls = []
                
                # Find all positive candidates that could be used to compensate
                domain = [
                    ('company_id', '=', company.id),
                    ('product_id', '=', product.id),
                    ('remaining_qty', '>', 0),
                    ('create_date', '>=', svls_to_vacuum[0].create_date),
                ]
                all_candidates = self.env['stock.valuation.layer'].sudo().search(domain)

                for svl_to_vacuum in svls_to_vacuum:
                    # Find candidates that were created after the current SVL
                    candidates = all_candidates.filtered(
                        lambda r: r.create_date > svl_to_vacuum.create_date
                                or (r.create_date == svl_to_vacuum.create_date
                                    and r.id > svl_to_vacuum.id)
                    )
                    
                    if not candidates:
                        continue
                        
                    qty_to_take_on_candidates = abs(svl_to_vacuum.remaining_qty)
                    qty_taken_on_candidates = 0
                    tmp_value = 0
                    
                    for candidate in candidates:
                        qty_taken_on_candidate = min(candidate.remaining_qty, qty_to_take_on_candidates)
                        qty_taken_on_candidates += qty_taken_on_candidate

                        candidate_unit_cost = candidate.remaining_value / candidate.remaining_qty
                        value_taken_on_candidate = qty_taken_on_candidate * candidate_unit_cost
                        value_taken_on_candidate = candidate.currency_id.round(value_taken_on_candidate)
                        new_remaining_value = candidate.remaining_value - value_taken_on_candidate

                        # Update candidate's remaining quantity and value
                        candidate_vals = {
                            'remaining_qty': candidate.remaining_qty - qty_taken_on_candidate,
                            'remaining_value': new_remaining_value
                        }
                        candidate.write(candidate_vals)
                        
                        if not (candidate.remaining_qty > 0):
                            all_candidates -= candidate

                        qty_to_take_on_candidates -= qty_taken_on_candidate
                        tmp_value += value_taken_on_candidate
                        
                        if float_is_zero(qty_to_take_on_candidates, precision_rounding=product.uom_id.rounding):
                            break

                    # Skip if nothing was taken
                    if float_is_zero(qty_taken_on_candidates, precision_rounding=product.uom_id.rounding):
                        continue
                        
                    # Update the SVL being vacuumed
                    remaining_value_before_vacuum = svl_to_vacuum.unit_cost * qty_taken_on_candidates
                    new_remaining_qty = svl_to_vacuum.remaining_qty + qty_taken_on_candidates
                    corrected_value = remaining_value_before_vacuum - tmp_value
                    
                    # Don't create a layer or an accounting entry if the corrected value is zero.
                    if svl_to_vacuum.currency_id.is_zero(corrected_value):
                        continue

                    corrected_value = svl_to_vacuum.currency_id.round(corrected_value)
                    
                    # Update the SVL
                    svl_to_vacuum.write({
                        'remaining_qty': new_remaining_qty,
                    })

                    # Only create compensation entries if allowed by company settings
                    if company.allow_negative_inventory_valuation_lines:
                        move = svl_to_vacuum.stock_move_id
                        vals = {
                            'product_id': product.id,
                            'value': corrected_value,
                            'unit_cost': 0,
                            'quantity': 0,
                            'remaining_qty': 0,
                            'stock_move_id': move.id,
                            'company_id': move.company_id.id,
                            'description': 'Revaluation of %s (negative inventory)' % (move.picking_id.name or move.name),
                            'stock_valuation_layer_id': svl_to_vacuum.id,
                        }
                        
                        # Create the stock valuation layer
                        vacuum_svl = self.env['stock.valuation.layer'].sudo().create(vals)
                        as_svls.append((vacuum_svl, svl_to_vacuum))

                # Process accounting entries if needed
                if product.valuation == 'real_time' and as_svls:
                    # Recompute standard price for average costing
                    if product.cost_method == 'average' and not float_is_zero(
                        product.quantity_svl, precision_rounding=product.uom_id.rounding
                    ):
                        product.sudo().with_context(disable_auto_svl=True).write({
                            'standard_price': product.value_svl / product.quantity_svl
                        })
                    
                    # Validate accounting entries
                    svl_ids = [x[0].id for x in as_svls if x[0]]
                    if svl_ids:
                        self.env['stock.valuation.layer'].browse(svl_ids)._validate_accounting_entries()
                        
                        # Create anglo-saxon expense entries
                        for vacuum_svl, svl_to_vacuum in as_svls:
                            if vacuum_svl:
                                self._create_fifo_vacuum_anglo_saxon_expense_entry(vacuum_svl, svl_to_vacuum)
                
                results.append(True)
                
            except Exception as e:
                _logger.error("Error in _run_fifo_vacuum for product %s: %s", product.display_name, str(e))
                results.append(False)
        
        return all(results)
