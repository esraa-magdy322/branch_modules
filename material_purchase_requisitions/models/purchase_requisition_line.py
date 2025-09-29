# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
import odoo.addons.decimal_precision as dp
from odoo.exceptions import  UserError
from odoo.exceptions import UserError, ValidationError


class MaterialPurchaseRequisitionLine(models.Model):
    _name = "material.purchase.requisition.line"
    _description = 'Material Purchase Requisition Lines'

    requisition_id = fields.Many2one(
        'material.purchase.requisition',
        string='Requisitions',
    )
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        required=True,
    )

    description = fields.Char(
        string='Description',
        required=True,
    )
    qty = fields.Float(
        string='Quantity',
        default=1,
        required=True,
    )
    wizard_qty = fields.Float(
        string='Requested QTY',
        default=1)
    uom = fields.Many2one(
        'uom.uom',  # product.uom in odoo11
        string='Unit of Measure',
        required=True,
    )
    partner_id = fields.Many2many(
        'res.partner',
        string='Vendors',
    )
    requisition_type = fields.Selection(
        selection=[
            ('internal', 'Internal Picking'),
            ('purchase', 'Purchase Order'),
        ],
        string='Requisition Action',
        default='purchase',
        related='requisition_id.requisition_type',
        required=True,
    )

    @api.onchange('product_id')
    def onchange_product_id(self):
        for rec in self:
            rec.description = rec.product_id.name
            rec.uom = rec.product_id.uom_id.id


# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
class MaterialPurchaseRequisitionLineAction(models.TransientModel):
    _name = 'line.wizard'
    partner_id = fields.Many2one(
        'res.partner',
        string='Vendors',
    )
    requisition_line_ids = fields.Many2many(comodel_name="material.purchase.requisition.line",
                                            string="Purchase Requisitions Line")

    def submit(self):
        purchase_obj = self.env['purchase.order']
        company_id = False
        custom_requisition_id = False
        origin = False
        po_line_vals = []
        for line in self.requisition_line_ids:
            company_id = line.requisition_id.company_id.id
            custom_requisition_id = line.requisition_id.id
            origin = line.requisition_id.name
            last_po = self.env['purchase.order.line'].search([('custom_requisition_line_id', '=', line.id)])
            last_qty = 0
            for rec in last_po:
                last_qty += rec.product_qty
            if line.wizard_qty > line.qty:
                raise ValidationError(
                    "You can not request quantity more than %s in product ( %s )" % (line.qty, line.product_id.name))
            if (last_qty + line.wizard_qty) > line.qty:
                raise ValidationError(
                    "You Have Already Requests For Quotation With the same product ( %s ) with quantity %s" % (
                    line.product_id.name, last_qty))
            po_line_vals.append((0, 0, {
                'product_id': line.product_id.id,
                'name': line.product_id.name,
                'product_qty': line.wizard_qty,
                'product_uom': line.uom.id,
                'date_planned': fields.Date.today(),
                'price_unit': line.product_id.standard_price,
                # 'account_analytic_id': line.requisition_id.analytic_account_id.id,
                'custom_requisition_line_id': line.id
            }))
            line.wizard_qty = 1
        if not self.partner_id:
            raise UserError(
                _('Please enter atleast one vendor on Requisition Lines for Requisition Action Purchase'))
        po_vals = {
            'partner_id': self.partner_id.id,
            'currency_id': self.env.user.company_id.currency_id.id,
            'date_order': fields.Date.today(),
            'company_id': company_id,
            'custom_requisition_id': custom_requisition_id,
            'origin': origin,
            'order_line': po_line_vals
        }
        purchase_order = purchase_obj.create(po_vals)
        return {
            'name': 'Request for Quotation',
            'view_mode': 'form',
            'res_model': 'purchase.order',
            'res_id': purchase_order.id,
            'target': 'current',
            'type': 'ir.actions.act_window',
        }
