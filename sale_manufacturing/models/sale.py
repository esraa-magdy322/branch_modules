# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class ExtendSaleOrder(models.Model):
    _inherit = 'sale.order'

    mo_ids = fields.One2many(string='MOs',
                             comodel_name='mrp.production',
                             inverse_name='sale_id')
    mo_count = fields.Integer(string='Mo count',
                              compute='_compute_mo_count',
                              readonly=True, store=True)
    deferred_revenue_status = fields.Selection(string="Deferred Revenue Status",
                                               selection=[
                                                   ('done', 'Closed'), ('partial', 'Partial'), ('none', 'None')],
                                               compute='get_deferred_revenue_status', store=True, default='none')
    delivery_status = fields.Selection(string="Delivery Status", compute='get_delivery_status_info', readonly=False, store=True,
                                       selection=[
                                           ('full', 'Closed'), 
                                           ('partial', 'Partial'), 
                                           ('pending', 'None'), 
                                           ('started', 'Started'),  
                                           ('cancel', 'Cancel')],
                                       )
    check_delivery_status = fields.Boolean(compute='get_delivery_status_info')

    def get_delivery_status_info(self):
        for rec in self:
            rec.check_delivery_status = False
            rec.get_delivery_status()

    def get_delivery_status(self):
        for rec in self:
            done = 0
            count = 0
            rec.delivery_status = 'pending'
            for pick in rec.picking_ids:
                count += 1
                if pick.state == 'done':
                    done += 1
                if count == done and count > 0:
                    rec.delivery_status = 'full'
                elif done > 0 and done != count:
                    rec.delivery_status = 'partial'
                elif pick.state == 'cancel':
                    rec.delivery_status = 'cancel'
                else:
                    rec.delivery_status = 'pending'

    is_have_done_mrp_qty = fields.Boolean(compute='compute_is_have_done_mrp_qty')
    mo_status = fields.Selection(string="MO Status",
                                 selection=[('done', 'Done'),
                                            ('none', 'None')],
                                 compute='get_mo_status')

    def get_mo_status(self):
        for rec in self:
            if len(rec.mo_ids) > 0:
                rec.mo_status = 'done'
            else:
                rec.mo_status = 'none'

    def compute_is_have_done_mrp_qty(self):
        for rec in self:
            all_qty_uom = 0
            all_qty_mrp = 0
            rec.is_have_done_mrp_qty = False
            for mrp in rec.mo_ids:
                if mrp.state == 'done':
                    all_qty_mrp += mrp.product_qty
            for line in rec.order_line:
                all_qty_uom += line.product_uom_qty
            if all_qty_mrp == all_qty_uom and rec.state == 'draft':
                rec.is_have_done_mrp_qty = True

    def get_deferred_revenue_status(self):
        for rec in self:
            assets = []
            done = 0
            count = 0
            rec.deferred_revenue_status = 'none'
            for invoice in rec.invoice_ids:
                for asset in invoice.asset_ids:
                    assets.append(asset.id)
            current_assets = self.env['account.asset'].search(
                [('id', 'in', assets)])
            for asset in current_assets:
                count += 1
                if asset.state == 'close':
                    done += 1
                if count == done and count > 0:
                    rec.deferred_revenue_status = 'done'
                elif done > 0 and done != count:
                    rec.deferred_revenue_status = 'partial'
                else:
                    rec.deferred_revenue_status = 'none'

    def action_open_mo_creation_wizard(self):
        product_ids = []
        mo_products_ids = []
        for mo in self.mo_ids:
            mo_products_ids.append(mo.product_id.id)
        for rec in self.order_line:
            qty = 0
            for mrp in self.mo_ids:
                if rec.id == mrp.sale_line_id.id:
                    qty += mrp.product_qty
            mrp_qty = qty
            if (rec.product_uom_qty - mrp_qty) > 0:
                product_ids.append(rec.product_id.id)
        return {
            "type": "ir.actions.act_window",
            "res_model": "mto.wizard",
            "context": {"default_product_ids_domain": product_ids},
            'view_mode': 'form',
            'target': 'new',
            "name": "Manufacturing Wizard",
        }

    def action_show_mo(self):
        if self.order_type == 'sponge':
            tree_view = self.env.ref("sales_manufacturing_specs.mrp_production_sponge_tree_view_update")
        elif self.order_type == 'furniture':
            tree_view = self.env.ref("sales_manufacturing_specs.mrp_production_furniture_tree_view_update")
        else:
            tree_view = self.env.ref("mrp.mrp_production_tree_view")
        return {
            "type": "ir.actions.act_window",
            "res_model": "mrp.production",
            "views": [[tree_view.id, "list"], [False, "form"]],
            "context": {"create": False},
            'view_mode': 'list,form',
            "domain": [["id", "in", self.mo_ids.ids]],
            "name": "Manufacturing order",
        }

    @api.depends('mo_ids')
    def _compute_mo_count(self):
        for record in self:
            record.mo_count = len(record.mo_ids)

    def get_mrp_status(self):
        for rec in self:
            done_qty = 0
            count_qty = 0
            rec.mrp_status = 'none'
            for product in rec.order_line:
                is_manufacture = 0
                for route in product.product_id.route_ids:
                    if route.name == "Manufacture" or route.name == "التصنيع":
                        is_manufacture = 1
                if is_manufacture == 1:
                    count_qty += round((product.product_uom_qty), 2)
            for mrp in rec.mo_ids:
                if mrp.state == 'done':
                    for route in mrp.product_id.route_ids:
                        if route.name == "Manufacture" or route.name == "التصنيع":
                            is_manufacture = 1
                    if is_manufacture == 1:
                        done_qty += round((mrp.product_qty), 2)
            if round((count_qty), 2) == round((done_qty), 2) and count_qty > 0:
                rec.mrp_status = 'done'
            elif done_qty > 0 and round((done_qty), 2) != round((count_qty), 2):
                rec.mrp_status = 'partial'
            else:
                rec.mrp_status = 'none'

    def action_cancel(self):
        res = super(ExtendSaleOrder, self).action_cancel()
        for mo in self.mo_ids:
            if mo.state == 'draft':
                mo.action_cancel()
            else:
                raise ValidationError(
                    'You Cannot Cancel SO That related with Not Draft MO !')
        return res


class SaleOrderLineInherit(models.Model):
    _inherit = 'sale.order.line'

    mrp_qty = fields.Float(string="Current Mrp Qty", compute='_get_mrp_qty')

    def _get_mrp_qty(self):
        for rec in self:
            rec.mrp_qty = 0
            qty = 0
            for mrp in rec.order_id.mo_ids:
                if mrp.sale_line_id:
                    if rec.id == mrp.sale_line_id.id:
                        qty += round((mrp.product_qty), 4)
            rec.mrp_qty = round((qty), 4)
