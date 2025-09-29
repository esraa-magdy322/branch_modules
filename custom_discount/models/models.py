# -*- coding: utf-8 -*-

from odoo import models, fields, api


class DiscountWizard(models.Model):
    _name = 'discount.wiz'
    _description = 'discount.wiz'

    discount_amount = fields.Float("Discount Amount", required=True)
    sale_order = fields.Many2one("sale.order")
    invoice_id = fields.Many2one("account.move")
    invoice_line_ids = fields.Many2many("account.move.line",
                                        domain="[('move_id','=',invoice_id)]")
    sale_order_line_ids = fields.Many2many("sale.order.line", domain="[('order_id','=',sale_order)]")

    def apply_discount(self):
        for rec in self:
            if rec.discount_amount:
                if rec.invoice_id:
                    # Add check to prevent division by zero
                    if rec.invoice_id.amount_untaxed:  # Only calculate if amount_untaxed is not zero
                        percentage = round(rec.discount_amount / rec.invoice_id.amount_untaxed * 100, 2)
                    else:
                        percentage = 0.0  # Default to zero discount if amount_untaxed is zero
                    if rec.invoice_line_ids:
                        rec.invoice_line_ids.with_context(check_move_validity=False).write({'discount': percentage})
                    else:
                        rec.invoice_id.invoice_line_ids.with_context(check_move_validity=False).write(
                            {'discount': percentage})
                    # Update for Odoo 18: _onchange_tax_total() was removed
                    # In Odoo 18, tax calculation is handled through _compute_tax_totals
                    # Just ensure the move recalculates all tax-related fields
                    rec.invoice_id.with_context(check_move_validity=False)._compute_tax_totals()
                    # Also invalidate any cached values to ensure UI updates
                    rec.invoice_id.invalidate_recordset(['amount_untaxed', 'amount_tax', 'amount_total'])

                if rec.sale_order:
                    # Add check to prevent division by zero
                    if rec.sale_order.amount_untaxed:  # Only calculate if amount_untaxed is not zero
                        percentage = round(rec.discount_amount / rec.sale_order.amount_untaxed * 100, 2)
                    else:
                        percentage = 0.0  # Default to zero discount if amount_untaxed is zero
                    if rec.sale_order_line_ids:
                        for j in rec.sale_order_line_ids:
                            j.discount = percentage
                    else:
                        for i in rec.sale_order.order_line:
                            i.discount = percentage


class AccountMove(models.Model):
    _inherit = 'account.move'
    _description = 'account.move'

    discount_amount = fields.Float("Discount Amount")

    def open_apply_discount(self):
        return {
            'name': "Apply Discount",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'discount.wiz',
            'target': 'new',
            'context': {'default_invoice_id': self.id}
        }


class SaleOrder(models.Model):
    _inherit = 'sale.order'
    _description = 'sale.order'

    discount_amount = fields.Float("Discount Amount")

    def open_apply_discount(self):
        return {
            'name': "Apply Discount",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'discount.wiz',
            'target': 'new',
            'context': {'default_sale_order': self.id}
        }
