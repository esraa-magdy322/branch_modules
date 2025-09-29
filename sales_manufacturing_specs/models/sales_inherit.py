# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from datetime import datetime, date
from odoo.tools import float_is_zero, float_compare, float_round
import logging

_logger = logging.getLogger(__name__)


class IRSequenceInherit(models.Model):
    _inherit = 'ir.sequence'

    sale_order_type = fields.Selection(string="Sale Order Type",
                                       selection=[('normal', 'Normal'), ('sponge', 'Sponge'),
                                                  ('furniture', 'Furniture'),
                                                  ('internal', 'Internal'), ])


class CompanyInherit(models.Model):
    _inherit = 'res.company'

    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')],
                                  required=True, default='normal')


class SalesOrderInherit(models.Model):
    _inherit = 'sale.order'

    commitment_date = fields.Datetime('Delivery Date', copy=False,
                                      help="This is the delivery date promised to the customer. "
                                           "If set, the delivery order will be scheduled based on "
                                           "this date rather than product lead times.")
    customer_mobile = fields.Char(string="Customer Mobile")
    # Added for Odoo 18 migration – keep legacy Studio field alive
    # Store as a related field so it stays in sync with `customer_mobile`
    x_mobile = fields.Char(string="Mobile", related="customer_mobile", store=True, readonly=False)
    delivery_status = fields.Selection(string="Delivery Status",
                                       selection=[
                                           ('done', 'Closed'), ('partial', 'Partial'), ('none', 'None'),
                                           ('cancel', 'Cancel')])

    check_delivery_status = fields.Boolean(compute='get_delivery_status_info')
    
    def _get_default_journal(self):
        """
        Get the default sale journal for the company.
        Priority:
        1. Look for active sale journals in the company
        2. Prefer journals with specific names for different types
        """
        company_id = self.company_id or self.env.company
        
        # Get all active sale journals for the company
        sale_journals = self.env['account.journal'].search([
            ('company_id', '=', company_id.id),
            ('type', '=', 'sale'),
            ('active', '=', True)
        ])
        
        if not sale_journals:
            return False
            
        # Try to match based on order type if available
        if hasattr(self, 'order_type') and self.order_type:
            if self.order_type == 'sponge':
                # Look for sponge sales journal
                sponge_journal = sale_journals.filtered(lambda j: 'اسفنج' in (j.name or ''))
                if sponge_journal:
                    return sponge_journal[0]
            elif self.order_type == 'furniture':
                # Look for furniture sales journal
                furniture_journal = sale_journals.filtered(lambda j: 'اثاث' in (j.name or '') or 'أثاث' in (j.name or ''))
                if furniture_journal:
                    return furniture_journal[0]
        
        # Return the first available sale journal
        return sale_journals[0]
    
    def _prepare_invoice(self):
        """
        Override to ensure correct journal_id is used for invoices.
        Don't copy journal_id from sale order if it's not a sale journal.
        If no journal_id, try to set a default one.
        """
        values = super(SalesOrderInherit, self)._prepare_invoice()
        
        # Check if journal_id was set and verify it's a sale journal
        if 'journal_id' in values and values.get('journal_id'):
            journal = self.env['account.journal'].browse(values['journal_id'])
            if journal.type != 'sale':
                # Remove incorrect journal_id to let the system find the correct one
                _logger.warning(f"Removing incorrect journal_id {journal.id} (type: {journal.type}) from invoice preparation for SO {self.name}")
                values.pop('journal_id', None)
        
        # If no journal_id, try to set a default sale journal
        if 'journal_id' not in values or not values.get('journal_id'):
            default_journal = self._get_default_journal()
            if default_journal:
                values['journal_id'] = default_journal.id
                _logger.info(f"Set default journal_id {default_journal.id} ({default_journal.name}) for invoice from SO {self.name}")
        
        return values

    @api.model
    def create(self, vals):
        result = super(SalesOrderInherit, self).create(vals)
        company_id = vals['company_id']
        company_id = self.env['res.company'].sudo().browse(company_id)
        if 'order_type' in vals:
            if vals['order_type'] == "internal":
                sequence_id = self.env['ir.sequence'].sudo().search(
                    [('company_id', '=', company_id.id), ('order_type', '=', "internal")], limit=1)
                vals['name'] = self.env['ir.sequence'].next_by_code(sequence_id.code)
            result.name = vals['name']
        return result

    @api.depends('picking_ids')
    def get_delivery_status_info(self):
        for rec in self:
            rec.check_delivery_status = False
            rec.get_delivery_status()

    def get_delivery_status(self):
        for rec in self:
            done = 0
            count = 0
            rec.delivery_status = 'none'
            for pick in rec.picking_ids:
                count += 1
                if pick.state == 'done':
                    done += 1
                if count == done and count > 0:
                    rec.delivery_status = 'done'
                elif done > 0 and done != count:
                    rec.delivery_status = 'partial'
                elif pick.state == 'cancel':
                    rec.delivery_status = 'cancel'
                else:
                    rec.delivery_status = 'none'

    @api.onchange('partner_id')
    def get_customer_mobile(self):
        self.customer_mobile = self.partner_id.mobile

    @api.model
    def update_customer_mobile(self):
        orders = self.env['sale.order'].sudo().search([])
        for rec in orders:
            rec.customer_mobile = rec.partner_id.mobile

    def get_warehouse_domain(self):
        user_id = False
        if self.user_id:
            user_id = self.user_id
        else:
            user_id = self.env.user
        if user_id:
            return user_id._get_warehouse_domain()
        else:
            return False

    def default_warehouse(self):
        warehouse_id = False
        user_id = False
        if self.user_id:
            user_id = self.user_id
        else:
            user_id = self.env.user
        if user_id.warehouse_ids:
            warehouse_id = user_id._get_default_warehouse_id()
            # default_vals = self.env['stock.warehouse'].search([('id', '=', warehouse_id.id)]).id
            if warehouse_id:
                return warehouse_id.id
        # return self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        return False

    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal'), ],
                                  required=True, default=lambda self: self.env.company.order_type)

    is_editable = fields.Boolean(compute='_check_is_editable')
    mrp_status = fields.Selection(string="MRP Status",
                                  selection=[('done', 'Done'), ('partial', 'Partial'), ('none', 'None')],
                                  compute='get_mrp_status')
    total_volume = fields.Float(string="Total Volume", compute="get_total_volume", store=True)
    warehouse_id = fields.Many2one(
        'stock.warehouse',
        string='Warehouse',
        required=True,
        check_company=True,
        default=default_warehouse,
        domain=get_warehouse_domain
    )
    user_id = fields.Many2one(
        'res.users', string='Salesperson', default=lambda self: self.env.user.id, required=True,
        domain=[])
    driver_id = fields.Many2one('res.users', string='Driver', default=None)


    def _init_column(self, column_name):
        """ Ensure the default warehouse_id is correctly assigned

        At column initialization, the ir.model.fields for res.users.property_warehouse_id isn't created,
        which means trying to read the property field to get the default value will crash.
        We therefore enforce the default here, without going through
        the default function on the warehouse_id field.
        """
        if column_name != "warehouse_id":
            return super(SalesOrderInherit, self)._init_column(column_name)
        field = self._fields[column_name]
        # default = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)
        # default = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id),('id', 'in', self.env.user.warehouse_ids.ids)], limit=1)
        default = self.env['res.users'].search([('id', '=', self.env.user.id)], limit=1).warehouse_ids.filtered(
            lambda b: b.company_id == self.env.company.id)
        value = field.convert_to_write(default, self)
        value = field.convert_to_column(value, self)
        if value is not None:
            _logger.debug("Table '%s': setting default value of new column %s to %r",
                          self._table, column_name, value)
            query = 'UPDATE "%s" SET "%s"=%s WHERE "%s" IS NULL' % (
                self._table, column_name, field.column_format, column_name)
            self._cr.execute(query, (value,))



    @api.depends('order_line.product_uom_qty')
    def get_total_volume(self):
        for i in self:
            i.total_volume = 0
            for rec in i.order_line:
                i.total_volume += rec.product_uom_qty

    def get_mrp_status(self):
        for rec in self:
            rec.mrp_status = 'none'


    @api.depends('date_order')
    def _check_is_editable(self):
        for rec in self:
            rec.is_editable = False
            if rec.order_type == 'furniture' and rec.date_order and rec.state != "draft":
                today_date = datetime.strptime(str(date.today()), "%Y-%m-%d")
                date_order = datetime.strptime(str(rec.date_order), "%Y-%m-%d %H:%M:%S")
                duration = abs((today_date.date() - date_order.date()).days)
                mrp_production_ids = rec.procurement_group_id.stock_move_ids.created_production_id.procurement_group_id.mrp_production_ids
                if mrp_production_ids:
                    for mrp in mrp_production_ids:
                        if duration <= 3 and mrp.state in ('draft', 'confirmed'):
                            rec.is_editable = True
                else:
                    if duration <= 3:
                        rec.is_editable = True

    def create_requisition(self):
        return {
            'name': _('Create New Requisition'),
            'view_mode': 'form',
            'res_model': 'material.purchase.requisition',
            'type': 'ir.actions.act_window',
        }

    def action_confirm(self):
        res = super(SalesOrderInherit, self).action_confirm()
        for rec in self:
            # mrp_production_ids = rec.procurement_group_id.stock_move_ids.created_production_id.procurement_group_id.mrp_production_ids
            procurement_groups = self.env['procurement.group'].search([('sale_id', 'in', self.ids)])
            mrp_production_ids = set(procurement_groups.stock_move_ids.created_production_id.ids) | \
                                 set(procurement_groups.mrp_production_ids.ids)
            for id in mrp_production_ids:
                mrp = self.env['mrp.production'].search([('id', '=', id)])
                mrp.order_type = rec.order_type
                mrp.commitment_date = rec.commitment_date
                mrp.partner_id = rec.partner_id
                date = datetime.today()
                mrp.mrp_start_date = date.strftime("%Y-%m-%d")
                for line in rec.order_line:
                    if line.product_id == mrp.product_id and line.product_uom_qty == mrp.product_qty:
                        if rec.order_type == 'sponge':
                            mrp.cut_type = line.cut_type
                            mrp.catalogue_no = line.catalogue_no
                            # mrp.dimensions_sponge = line.dimensions_sponge
                            mrp.length_sponge = line.length_sponge
                            mrp.width_sponge = line.width_sponge
                            mrp.height_sponge = line.height_sponge
                            mrp.units_qty = line.units_qty
                            mrp.sponge_note = line.sponge_note
                        elif rec.order_type == 'furniture':
                            mrp.product_cloth = line.product_cloth
                            mrp.product_color = line.product_color
                            mrp.product_pin = line.product_pin
                            mrp.dimensions_furniture = line.dimensions_furniture
                            mrp.note = line.note
            for stock in rec.picking_ids:
                stock.order_type = rec.order_type
                stock.driver_id = rec.driver_id
            for line in rec.order_line:
                for move in line.move_ids:
                    if move.product_id == line.product_id:
                        if rec.order_type == 'sponge':
                            move.cut_type = line.cut_type
                            move.catalogue_no = line.catalogue_no
                            # move.dimensions_sponge = line.dimensions_sponge
                            move.length_sponge = line.length_sponge
                            move.width_sponge = line.width_sponge
                            move.height_sponge = line.height_sponge
                            move.units_qty = line.units_qty
                            move.sponge_note = line.sponge_note
                            move.product_uom_qty = round((line.product_uom_qty), 4)
                        elif rec.order_type == 'furniture':
                            move.product_cloth = line.product_cloth
                            move.product_color = line.product_color
                            move.product_pin = line.product_pin
                            move.dimensions_furniture = line.dimensions_furniture
                            move.note = line.note
                    for move_line in move.move_line_ids:
                        if move.product_id == move_line.product_id:
                            if rec.order_type == 'sponge':
                                move_line.cut_type = line.cut_type
                                move_line.catalogue_no = line.catalogue_no
                                # move_line.dimensions_sponge = line.dimensions_sponge
                                move_line.length_sponge = line.length_sponge
                                move_line.width_sponge = line.width_sponge
                                move_line.height_sponge = line.height_sponge
                                move_line.units_qty = line.units_qty
                                move_line.sponge_note = line.sponge_note
                                move_line.quantity = round((line.product_uom_qty), 4)
                            elif rec.order_type == 'furniture':
                                move_line.product_cloth = line.product_cloth
                                move_line.product_color = line.product_color
                                move_line.product_pin = line.product_pin
                                move_line.dimensions_furniture = line.dimensions_furniture
                                move_line.note = line.note
        return res


class SaleOrderLineInherit(models.Model):
    _inherit = 'sale.order.line'

    cut_type = fields.Selection(string="Cut Type", selection=[('plain', 'Plain'), ('curvy', 'Curvy'), ])
    catalogue_no = fields.Char(string="Catalogue No")
    # dimensions_sponge = fields.Char(string='Dimensions')
    length_sponge = fields.Float(string="Length CM")
    width_sponge = fields.Float(string="Width CM")
    height_sponge = fields.Float(string="Height CM")
    units_qty = fields.Float(string='Units Qty')
    delivered_units_qty = fields.Float(string='Delivered Units Qty', compute='get_delivered_units_qty')
    invoiced_units_qty = fields.Float(string='Invoiced Units Qty', compute='get_invoiced_units_qty')
    sponge_note = fields.Char(string='Notes')
    product_cloth = fields.Char(string="Cloth")
    product_color = fields.Many2one(comodel_name="product.color", string="Legs")
    product_pin = fields.Many2one(comodel_name="product.pin", string="Pins")
    dimensions_furniture = fields.Char(string="Dimensions")
    note = fields.Char(string="Notes")
    # route_ids = fields.Many2many(comodel_name="stock.location.route", related="product_id.route_ids")
    route_ids = fields.Many2many(comodel_name="stock.route", related="product_id.route_ids")
    is_manufacture = fields.Boolean(compute='_check_is_manufacture')
    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')],
                                  related='order_id.order_type')

    def get_invoiced_units_qty(self):
        for rec in self:
            invoiced_units_qty = 0
            for invoice in rec.order_id.invoice_ids:
                if invoice.state == 'posted':
                    if invoice.move_type == 'out_refund':
                        for invoice_line in invoice.invoice_line_ids:
                            if invoice_line.sale_line_ids:
                                if rec.id in invoice_line.sale_line_ids.ids:
                                    invoiced_units_qty -= invoice_line.units_qty
                    elif invoice.move_type == 'out_invoice':
                        for invoice_line in invoice.invoice_line_ids:
                            if invoice_line.sale_line_ids:
                                if rec.id in invoice_line.sale_line_ids.ids:
                                    invoiced_units_qty += invoice_line.units_qty
            rec.invoiced_units_qty = invoiced_units_qty

    def get_delivered_units_qty(self):
        for rec in self:
            delivered_units_qty = 0
            if rec.qty_delivered > 0 and rec.order_type == 'sponge' and (
                        (rec.length_sponge / 100) * (rec.width_sponge / 100) * (rec.height_sponge / 100))>0:
                delivered_units_qty = rec.qty_delivered / (
                        (rec.length_sponge / 100) * (rec.width_sponge / 100) * (rec.height_sponge / 100))
            rec.delivered_units_qty = delivered_units_qty

    def update_mrp(self):
        for rec in self:
            return {
                'name': 'Update MRP',
                'view_mode': 'form',
                'res_model': 'update.wizard',
                'target': 'new',
                'type': 'ir.actions.act_window',
                'context': {
                    'default_line_id': rec.id,
                    'default_product_cloth': rec.product_cloth,
                    'default_product_color': rec.product_color.id,
                    'default_product_pin': rec.product_pin.id,
                    'default_dimensions_furniture': rec.dimensions_furniture,
                    'default_note': rec.note
                }}

    @api.depends('route_ids')
    def _check_is_manufacture(self):
        for rec in self:
            rec.is_manufacture = False
            for route in rec.route_ids:
                if route.name == "Manufacture" or route.name == "التصنيع":
                    rec.is_manufacture = True

    @api.onchange('length_sponge', 'width_sponge', 'height_sponge', 'units_qty')
    def get_sponge_qty(self):
        dimensions = (self.length_sponge / 100) * (self.width_sponge / 100) * (self.height_sponge / 100)
        self.product_uom_qty = dimensions * self.units_qty

    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)
        res["origin"] = self.order_id.name
        return res


class ProductCloth(models.Model):
    _name = 'product.cloth'
    _rec_name = 'name'
    name = fields.Char()


class ProductColor(models.Model):
    _name = 'product.color'
    _rec_name = 'name'
    name = fields.Char()


class ProductPins(models.Model):
    _name = 'product.pin'
    _rec_name = 'name'
    name = fields.Char()


class SaleAdvancePaymentInvInherit(models.TransientModel):
    _inherit = 'sale.advance.payment.inv'

    def create_invoices(self):
        res = super(SaleAdvancePaymentInvInherit, self).create_invoices()
        sale_orders = self.env['sale.order'].browse(self._context.get('active_ids', []))
        for rec in sale_orders:
            for line in rec.order_line:
                invoice = self.env['account.move'].sudo().search([('id', 'in', rec.invoice_ids.ids)], order="id desc",
                                                                 limit=1)
                invoice.order_type = rec.order_type
                invoice.total_volume = rec.total_volume
                for invoice_line in invoice.invoice_line_ids:
                    if line.product_id == invoice_line.product_id and line.id in invoice_line.sale_line_ids.ids:
                        if rec.order_type == 'sponge':
                            transfer_units_qty_value = self.env['stock.move'].sudo().search(
                                [('sale_line_id', '=', line.id), ('product_uom_qty', '=', invoice_line.quantity)],
                                limit=1)
                            invoice_line.cut_type = line.cut_type
                            invoice_line.catalogue_no = line.catalogue_no
                            invoice_line.length_sponge = line.length_sponge
                            invoice_line.width_sponge = line.width_sponge
                            invoice_line.height_sponge = line.height_sponge
                            invoice_line.units_qty = abs(line.delivered_units_qty - line.invoiced_units_qty)
                            # line.invoiced_units_qty = line.delivered_units_qty
                            invoice_line.sponge_note = line.sponge_note
                        elif rec.order_type == 'furniture':
                            invoice_line.product_cloth = line.product_cloth
                            invoice_line.product_color = line.product_color
                            invoice_line.product_pin = line.product_pin
                            invoice_line.dimensions_furniture = line.dimensions_furniture
                            invoice_line.note = line.note
        return res


class PurchaseOrderInherit(models.Model):
    _inherit = 'purchase.order'

    # @api.model
    # def _default_picking_type_x(self):
    #     return False

    @api.model
    def _default_picking_type(self):
        return self._get_picking_type(self.env.context.get('company_id') or self.env.company.id)

    READONLY_STATES = {
        'purchase': [('readonly', True)],
        'done': [('readonly', True)],
        'cancel': [('readonly', True)],
    }

    picking_type_id = fields.Many2one('stock.picking.type', 'Deliver To',  required=True,
                                      default=_default_picking_type,
                                      domain="['|', ('warehouse_id', '=', False), ('warehouse_id.company_id', '=', company_id)]",
                                      help="This will determine operation type of incoming shipment")

    delivery_status = fields.Selection(string="Delivery Status",
                                       selection=[('done', 'Closed'), ('partial', 'Partial'), ('none', 'None')])

    check_delivery_status = fields.Boolean(compute='get_delivery_status_info')

    def _default_picking_type(self):
        return self._get_picking_type(self.env.context.get('company_id') or self.env.company.id)

    def _get_default_journal(self):
        """
        Get the default purchase journal for the company.
        """
        company_id = self.company_id or self.env.company
        
        # Get all active purchase journals for the company
        purchase_journals = self.env['account.journal'].search([
            ('company_id', '=', company_id.id),
            ('type', '=', 'purchase'),
            ('active', '=', True)
        ])
        
        if not purchase_journals:
            return False
            
        # Return the first available purchase journal
        return purchase_journals[0]
    
    def _prepare_invoice(self):
        """
        Override to ensure correct journal_id is used for vendor bills.
        Don't copy journal_id from purchase order if it's not a purchase journal.
        If no journal_id, try to set a default one.
        """
        values = super(PurchaseOrderInherit, self)._prepare_invoice()
        
        # Check if journal_id was set and verify it's a purchase journal
        if 'journal_id' in values and values.get('journal_id'):
            journal = self.env['account.journal'].browse(values['journal_id'])
            if journal.type != 'purchase':
                # Remove incorrect journal_id to let the system find the correct one
                _logger.warning(f"Removing incorrect journal_id {journal.id} (type: {journal.type}) from vendor bill preparation for PO {self.name}")
                values.pop('journal_id', None)
        
        # If no journal_id, try to set a default purchase journal
        if 'journal_id' not in values or not values.get('journal_id'):
            default_journal = self._get_default_journal()
            if default_journal:
                values['journal_id'] = default_journal.id
                _logger.info(f"Set default journal_id {default_journal.id} ({default_journal.name}) for vendor bill from PO {self.name}")
        
        return values

    @api.depends('picking_ids')
    def get_delivery_status_info(self):
        for rec in self:
            rec.check_delivery_status = False
            rec.get_delivery_status()

    def get_delivery_status(self):
        for rec in self:
            done = 0
            count = 0
            rec.delivery_status = 'none'
            for pick in rec.picking_ids:
                count += 1
                if pick.state == 'done':
                    done += 1
            if count > 0:
                if count == done:
                    rec.delivery_status = 'done'
                elif done > 0:
                    rec.delivery_status = 'partial'
                else:
                    rec.delivery_status = 'none'
