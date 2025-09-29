import logging

_logger = logging.getLogger(__name__)
from collections import defaultdict

from odoo import _, api, Command, fields, models
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_compare, float_is_zero, float_round
from odoo.tools.misc import clean_context, OrderedSet
from odoo.exceptions import UserError, ValidationError


class StockPickingInherit(models.Model):
    _inherit = 'stock.picking'

    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')])
    location_id = fields.Many2one(
        'stock.location', "Source Location",
        default=lambda self: self.env['stock.picking.type'].browse(
            self._context.get('default_picking_type_id')).default_location_src_id,
        check_company=True, required=True,
        readonly= True, domain=lambda self: self._domain_location_id())
    # , domain = "[('id', 'in', user.location_ids)]"
    location_dest_id = fields.Many2one(
        'stock.location', "Destination Location",
        default=lambda self: self.env['stock.picking.type'].browse(
            self._context.get('default_picking_type_id')).default_location_dest_id,
        check_company=True, required=True,
        readonly= True, domain=lambda self: self._domain_location_dest_id())

    account_dest_id = fields.Many2one(
        'account.account', related="location_dest_id.valuation_in_account_id", store=True)

    sales_order_id = fields.Many2many(comodel_name="sale.order", string="Sales Order", domain=[('state', '=', 'sale')])

    driver_id = fields.Many2one('res.users', string='Driver', default=None)
    is_have_internal_operation = fields.Boolean(compute="check_is_have_internal_operation")
    is_have_outgoing_operation = fields.Boolean(compute="check_is_have_internal_operation")
    usage = fields.Selection([
        ('supplier', 'Vendor Location'),
        ('view', 'View'),
        ('internal', 'Internal Location'),
        ('customer', 'Customer Location'),
        ('inventory', 'Inventory Loss'),
        ('production', 'Production'),
        ('transit', 'Transit Location')], related='location_dest_id.usage')

    is_no_units_qty = fields.Boolean(string="No Units Qty", )

    # , domain = "[('id', 'in', user.location_dest_ids)]"
    @api.depends('picking_type_id')
    def check_is_have_internal_operation(self):
        for rec in self:
            rec.is_have_internal_operation = False
            rec.is_have_outgoing_operation = False
            if rec.picking_type_id.code == 'internal':
                rec.is_have_internal_operation = True
            if rec.picking_type_id.code == 'outgoing':
                rec.is_have_outgoing_operation = True

    def _domain_location_id(self):
        location_list = []
        current_login = self.env.user
        for record in current_login.location_ids:
            location_list.append(record.id)
        return [("id", "in", location_list)]

    def _domain_location_dest_id(self):
        location_list = []
        current_login = self.env.user
        for record in current_login.location_dest_ids:
            location_list.append(record.id)
        return [("id", "in", location_list)]


    def _create_backorder_picking(self):
        """Create a backorder picking.
        This method is called when validating a picking without processing all moves.
        It creates a backorder picking to process the remaining moves.
        
        This implementation creates a new picking directly instead of using copy
        to avoid any issues with copying complex fields.
        """
        self.ensure_one()
        
        # Create a new picking directly instead of copying
        backorder_vals = {
            'name': '/',
            'backorder_id': self.id,
            'picking_type_id': self.picking_type_id.id,
            'state': 'draft',
            'origin': self.origin or '',
            'location_id': self.location_id.id,
            'location_dest_id': self.location_dest_id.id,
            'order_type': self.order_type,
            'is_no_units_qty': self.is_no_units_qty,
            'note': self.note,
            'partner_id': self.partner_id.id,
            'company_id': self.company_id.id,
            'scheduled_date': self.scheduled_date,
            'priority': self.priority,
            'move_type': self.move_type,  # Shipping Policy (partial or all at once)
        }
        
        # Create the new picking
        new_picking = self.env['stock.picking'].create(backorder_vals)
        
        # Add the sales_order_id if it exists - do this after creation to avoid copy issues
        if self.sales_order_id:
            new_picking.sales_order_id = self.sales_order_id
            
        return new_picking

    def action_assign(self):
        res = super(StockPickingInherit, self).action_assign()
        for stock in self:
            for operation in stock.move_ids_without_package:
                for rec in operation.move_line_ids:
                    rec.cut_type = operation.cut_type
                    rec.catalogue_no = operation.catalogue_no
                    rec.length_sponge = operation.length_sponge
                    rec.width_sponge = operation.width_sponge
                    rec.height_sponge = operation.height_sponge
                    rec.sponge_note = operation.sponge_note
        return res

    def action_confirm(self):
        res = super(StockPickingInherit, self).action_confirm()
        for stock in self:
            related_pickings = self.env['stock.picking'].search([('origin', '=', stock.name)])
            for rec in related_pickings:
                rec.sales_order_id = stock.sales_order_id
        return res

    def action_set_quantities_to_reservation(self):
        """Set quantities to reserved amounts for all move lines.
        This restores the Odoo 15 functionality for the 'Set Quantities' button."""
        for picking in self:
            for move in picking.move_ids:
                # If the move has detailed operations (move_lines), update their quantities
                if move.move_line_ids:
                    for move_line in move.move_line_ids:
                        # Set the quantity done to match the move's demand
                        # In Odoo 18, quantity is the done quantity field
                        if not move_line.quantity:
                            # Calculate the proportion of this move_line compared to total
                            if len(move.move_line_ids) == 1:
                                # Single line, set full quantity
                                move_line.quantity = move.product_uom_qty
                            else:
                                # Multiple lines, keep existing proportions if any
                                move_line.quantity = move_line.quantity_product_uom
                        
                        # Also update units_qty if it's a sponge order
                        if picking.order_type == 'sponge' and move_line.units_qty == 0:
                            # Set units_qty to match quantity for sponge orders
                            move_line.units_qty = move_line.quantity
                else:
                    # If there are no move lines but the move has demand, create them
                    if move.product_uom_qty > 0:
                        vals = {
                            'move_id': move.id,
                            'product_id': move.product_id.id,
                            'product_uom_id': move.product_uom.id,
                            'location_id': move.location_id.id,
                            'location_dest_id': move.location_dest_id.id,
                            'picking_id': picking.id,
                            'company_id': picking.company_id.id,
                            'quantity': move.product_uom_qty,
                        }
                        # Add units_qty for sponge orders
                        if picking.order_type == 'sponge':
                            vals['units_qty'] = move.product_uom_qty
                        self.env['stock.move.line'].create(vals)
        return True

    def button_validate(self):
        # Get from_backorder from context instead of parameter to be compatible with Studio approval
        from_backorder = self.env.context.get('from_backorder', False)
        res = super(StockPickingInherit, self).button_validate()
        if not self.is_no_units_qty and not from_backorder:
            for rec in self.move_line_ids_without_package:
                if rec.units_qty == 0 and rec.picking_type_id.code == 'outgoing' and self.order_type == 'sponge':
                    raise ValidationError('You Have to enter units qty in Detailed Operations !')
                # if rec.move_id.to_refund:
                #     rec.move_id.sale_line_id.delivered_units_qty -= rec.units_qty
                # else:
                #     rec.move_id.sale_line_id.delivered_units_qty += rec.units_qty

        return res

    def get_products(self):
        for rec in self:
            if rec.state == 'draft':
                lineDict = []
                rec.sudo().write({'move_ids_without_package': False})
                for sale in rec.sales_order_id:
                    for line in sale.order_line:
                        if line.product_id:
                            lineDict = {
                                'name': line.name,
                                'product_id': line.product_id,
                                'product_uom_qty': round((line.product_uom_qty), 4),
                                'product_uom': line.product_uom.id,
                                'location_id': rec.location_id.id,
                                'location_dest_id': rec.location_dest_id.id,
                            }
                            rec.sudo().write({
                                'move_ids_without_package': [(0, 5, lineDict)]
                            })

    def update_old_detailed_operations(self):
        for stock in self:
            for operation in stock.move_ids_without_package:
                for rec in operation.move_line_ids:
                    rec.cut_type = operation.cut_type
                    rec.catalogue_no = operation.catalogue_no
                    rec.length_sponge = operation.length_sponge
                    rec.width_sponge = operation.width_sponge
                    rec.height_sponge = operation.height_sponge
                    rec.sponge_note = operation.sponge_note
                    rec.units_qty = operation.units_qty
            if not stock.is_no_units_qty:
                for rec in stock.move_line_ids_without_package:
                    rec.move_id.sale_line_id.delivered_units_qty = rec.units_qty


class StockMoveInherit(models.Model):
    _inherit = 'stock.move'

    def _should_be_assigned(self):
        """Override to allow picking assignment for manufacturing order moves.
        
        Odoo 18 core prevents MO moves from being assigned to pickings.
        This override restores the Odoo 15 behavior where MO moves can have pickings.
        """
        # For moves linked to manufacturing orders, we want them to be assigned
        # to pickings (both raw material and finished product moves)
        if self.production_id or self.raw_material_production_id:
            # Call the base stock.move implementation, not the mrp one
            # This checks if the move has no picking and has a picking_type
            return bool(not self.picking_id and self.picking_type_id)
        # For other moves, use the standard behavior
        return super()._should_be_assigned()
    
    @api.depends('picking_id.location_dest_id.usage')
    def default_location_dest(self):
        for rec in self:
            if rec.picking_id and rec.location_dest_id:
                rec.usage = rec.picking_id.location_dest_id.usage
            elif rec.location_dest_id:
                rec.usage = rec.location_dest_id.usage
            # Check for inventory location and set loss account
            if rec.picking_id and rec.picking_id.location_dest_id:
                if rec.picking_id.location_dest_id.usage == "inventory":
                    if rec.picking_id.location_dest_id.valuation_in_account_id:
                        rec.loss_account_id = rec.picking_id.location_dest_id.valuation_in_account_id.id
        return False

    cut_type = fields.Selection(string="Cut Type", selection=[('plain', 'Plain'), ('curvy', 'Curvy'), ])
    catalogue_no = fields.Char(string="Catalogue No")
    loss_account_id = fields.Many2one(comodel_name="account.account", string="Account")
    # dimensions_sponge = fields.Char(string='Dimensions')
    is_loss_return = fields.Boolean(string='Is Return')
    product_cost = fields.Float(string="Cost", related="product_id.standard_price")
    total_product_cost = fields.Float(string="Total", compute="get_total_cost")
    length_sponge = fields.Float(string="Length CM")
    width_sponge = fields.Float(string="Width CM")
    height_sponge = fields.Float(string="Height CM")
    units_qty = fields.Float(string='Units Qty')
    sponge_note = fields.Char(string='Notes')
    product_cloth = fields.Char(string="Cloth")
    product_color = fields.Many2one(comodel_name="product.color", string="Legs")
    product_pin = fields.Many2one(comodel_name="product.pin", string="Pins")
    dimensions_furniture = fields.Char(string="Dimensions")
    note = fields.Char(string="Notes")
    # Odoo 18 uses analytic_distribution instead of account_analytic_id
    # analytic_tag_ids = fields.Many2many('account.analytic.tag', string='Analytic Tags')
    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')],
                                  related='sale_line_id.order_id.order_type')
    usage = fields.Selection([
        ('supplier', 'Vendor Location'),
        ('view', 'View'),
        ('internal', 'Internal Location'),
        ('customer', 'Customer Location'),
        ('inventory', 'Inventory Loss'),
        ('production', 'Production'),
        ('transit', 'Transit Location')], related='picking_id.location_dest_id.usage')

    def action_show_details(self):
        self.ensure_one()
        action = super().action_show_details()
        self.move_line_ids.unlink()

        return action

    @api.depends('product_id', 'product_cost')
    def get_total_cost(self):
        for rec in self:
            rec.total_product_cost = rec.product_cost * rec.quantity

    @api.onchange('quantity')
    def override_stock_move_units_qty(self):
        for rec in self.move_line_ids:
            self.units_qty = rec.quantity

    @api.onchange('move_line_ids')
    def get_lines_data(self):
        for rec in self.move_line_ids:
            rec.length_sponge = self.length_sponge
            rec.width_sponge = self.width_sponge
            rec.height_sponge = self.height_sponge
            rec.sponge_note = self.sponge_note

    def auto_fill_analytic_account_cron(self):
        # This method is updated for Odoo 18's analytic distribution system
        moves = self.env['stock.move'].search([])
        for move in moves:
            # In Odoo 18, we would use analytic_distribution instead
            # This is a placeholder method that needs proper implementation
            # based on your business requirements
            pass

    def _generate_valuation_lines_data(self, partner_id, qty, debit_value, credit_value, debit_account_id,
                                       credit_account_id,  svl_id, description):
        # This method returns a dictionary to provide an easy extension hook to modify the valuation lines (see purchase for an example)
        self.ensure_one()
        if self.usage == 'inventory':
            debit_line_vals = {
                'name': description,
                'product_id': self.product_id.id,
                'quantity': round((qty), 4),
                'product_uom_id': self.product_id.uom_id.id,
                'ref': description,
                'partner_id': partner_id,
                'debit': debit_value if debit_value > 0 else 0,
                'credit': -debit_value if debit_value < 0 else 0,
                'account_id': self.loss_account_id.id,
                # 'analytic_account_id': self.account_analytic_id.id,
                # 'analytic_tag_ids': [(6, False, self.analytic_tag_ids.ids)],
            }
        elif self.is_loss_return == True:
            debit_line_vals = {
                'name': description,
                'product_id': self.product_id.id,
                'quantity': round((qty), 4),
                'product_uom_id': self.product_id.uom_id.id,
                'ref': description,
                'partner_id': partner_id,
                'debit': debit_value if debit_value > 0 else 0,
                'credit': -debit_value if debit_value < 0 else 0,
                'account_id': self.loss_account_id.id,
                # 'analytic_account_id': self.account_analytic_id.id,
                # 'analytic_tag_ids': [(6, False, self.analytic_tag_ids.ids)],
            }
        else:
            debit_line_vals = {
                'name': description,
                'product_id': self.product_id.id,
                'quantity': round((qty), 4),
                'product_uom_id': self.product_id.uom_id.id,
                'ref': description,
                'partner_id': partner_id,
                'debit': debit_value if debit_value > 0 else 0,
                'credit': -debit_value if debit_value < 0 else 0,
                # In Odoo 18, analytic accounting uses analytic_distribution instead
                # Handle case where sale_line_id might not exist
                'analytic_distribution': self.sale_line_id.analytic_distribution if self.sale_line_id else False,
                'account_id': debit_account_id,
                # 'sale_line_ids': [(6, 0, [self.sale_line_id.id])],
                'origin': self.sale_line_id.order_id.name if self.sale_line_id else False,
            }
            if self.sale_line_id:
                debit_line_vals['sale_line_ids'] = [(6, 0, [self.sale_line_id.id])]

        credit_line_vals = {
            'name': description,
            'product_id': self.product_id.id,
            'quantity': round((qty), 4),
            'product_uom_id': self.product_id.uom_id.id,
            'ref': description,
            'partner_id': partner_id,
            'credit': credit_value if credit_value > 0 else 0,
            'debit': -credit_value if credit_value < 0 else 0,
            'account_id': credit_account_id,
            'origin': self.sale_line_id.order_id.name if self.sale_line_id and self.sale_line_id.order_id else '',
        }
        # Add analytic distribution if sale_line_id exists
        if self.sale_line_id and hasattr(self.sale_line_id, 'analytic_distribution') and self.sale_line_id.analytic_distribution:
            credit_line_vals['analytic_distribution'] = self.sale_line_id.analytic_distribution
        if self.sale_line_id:
            credit_line_vals['sale_line_ids'] = [(6, 0, [self.sale_line_id.id])]

        rslt = {'credit_line_vals': credit_line_vals, 'debit_line_vals': debit_line_vals}
        if credit_value != debit_value:
            # for supplier returns of product in average costing method, in anglo saxon mode
            diff_amount = debit_value - credit_value
            price_diff_account = self.product_id.property_account_creditor_price_difference

            if not price_diff_account:
                price_diff_account = self.product_id.categ_id.property_account_creditor_price_difference_categ
            if not price_diff_account:
                raise UserError(
                    _('Configuration error. Please configure the price difference account on the product or its category to process this operation.'))

            rslt['price_diff_line_vals'] = {
                'name': self.name,
                'product_id': self.product_id.id,
                'quantity': round((qty), 4),
                'product_uom_id': self.product_id.uom_id.id,
                'ref': description,
                'partner_id': partner_id,
                'credit': diff_amount > 0 and diff_amount or 0,
                'debit': diff_amount < 0 and -diff_amount or 0,
                'account_id': price_diff_account.id,
                # 'sale_line_ids': [(6, 0, [self.sale_line_id.id])],
                'origin': self.sale_line_id.order_id.name,
            }
            if self.sale_line_id:
                rslt['price_diff_line_vals']['sale_line_ids'] = [(6, 0, [self.sale_line_id.id])]

        return rslt

class StockMoveLineInherit(models.Model):
    _inherit = 'stock.move.line'

    cut_type = fields.Selection(string="Cut Type", selection=[('plain', 'Plain'), ('curvy', 'Curvy'), ])
    catalogue_no = fields.Char(string="Catalogue No")
    length_sponge = fields.Float(string="Length CM")
    width_sponge = fields.Float(string="Width CM")
    height_sponge = fields.Float(string="Height CM")
    units_qty = fields.Float(string='Units Qty')
    sponge_note = fields.Char(string='Notes')
    product_cloth = fields.Char(string="Cloth")
    product_color = fields.Many2one(comodel_name="product.color", string="Legs")
    product_pin = fields.Many2one(comodel_name="product.pin", string="Pins")
    dimensions_furniture = fields.Char(string="Dimensions")
    note = fields.Char(string="Notes")
    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')],
                                  related='move_id.sale_line_id.order_id.order_type')
    product_cost = fields.Float(string="Cost", related="product_id.standard_price")
    total_product_cost = fields.Float(string="Total", compute="get_total_cost")
    sale_line_ids = fields.Many2many(
        'sale.order.line',
        'sale_order_line_stock_rel',
        'stock_line_id', 'order_line_id',
        string='Sales Order Lines', readonly=True, copy=False)
    picking_type_id = fields.Many2one('stock.picking.type', 'Picking Type',
                                      related='picking_id.picking_type_id',
                                      readonly=True,
                                      store=True)

    @api.depends('product_id', 'product_cost')
    def get_total_cost(self):
        for rec in self:
            rec.total_product_cost = rec.product_cost * rec.qty_done

    @api.onchange('location_id')
    def get_lines_data(self):
        self.cut_type = self.move_id.cut_type
        self.catalogue_no = self.move_id.catalogue_no
        self.note = self.move_id.note
        self.length_sponge = self.move_id.length_sponge
        self.width_sponge = self.move_id.width_sponge
        self.height_sponge = self.move_id.height_sponge
        dimensions = (self.length_sponge / 100) * (self.width_sponge / 100) * (self.height_sponge / 100)
        self.qty_done = dimensions * self.units_qty

    @api.onchange('length_sponge', 'width_sponge', 'height_sponge', 'units_qty')
    def get_sponge_qty(self):
        dimensions = (self.length_sponge / 100) * (self.width_sponge / 100) * (self.height_sponge / 100)
        self.qty_done = dimensions * self.units_qty


class StockTypeInherit(models.Model):
    _inherit = 'stock.picking.type'
    users_ids = fields.Many2many(comodel_name="res.users", string="Users")


class ResUsersInherit(models.Model):
    _inherit = 'res.users'
    location_ids = fields.Many2many(comodel_name="stock.location", relation="location_ids_relation", column1="user_id",
                                    column2="location_id", string="Source Location", )
    location_dest_ids = fields.Many2many(comodel_name="stock.location", relation="location_dest_ids_relation",
                                         column1="user_id", column2="dest_id", string="Source Location", )
    sector_permission_ids = fields.One2many(comodel_name="sector.permission", inverse_name="user_id")


class StockSector(models.Model):
    _name = 'stock.sector'
    _rec_name = 'name'
    name = fields.Char(required=True)


class SectorPermissions(models.Model):
    _name = 'sector.permission'

    sector_id = fields.Many2one(comodel_name="stock.sector", string="Sector", required=True)
    is_1st_approver = fields.Boolean(string="1st Approver", )
    is_2st_approver = fields.Boolean(string="2st Approver", )
    is_3st_approver = fields.Boolean(string="3st Approver", )
    is_4st_approver = fields.Boolean(string="4st Approver", )
    is_5st_approver = fields.Boolean(string="5st Approver", )
    is_6st_approver = fields.Boolean(string="6st Approver", )
    is_7st_approver = fields.Boolean(string="7st Approver", )
    is_8st_approver = fields.Boolean(string="8st Approver", )
    is_9st_approver = fields.Boolean(string="9st Approver", )
    is_10st_approver = fields.Boolean(string="10st Approver", )
    user_id = fields.Many2one(comodel_name="res.users")


class ProductTemplateInherit(models.Model):
    _inherit = 'product.template'

    def _get_default_sector(self):
        # Try to find an existing sector or create a new default one
        default_sector = self.env['stock.sector'].search([], limit=1)
        if not default_sector:
            default_sector = self.env['stock.sector'].create({'name': 'General'})
        return default_sector.id

    sector_id = fields.Many2one(comodel_name="stock.sector", string="Sector", required=True, default=_get_default_sector)
    is_have_cmp_pr_fr_bom_cron = fields.Boolean(string="Compute Price From BoM Cron")

    def button_bom_cost_cron(self):
        _logger.critical("update prices  for products ")

        self = self.sudo()
        product_ids = self.env['product.template'].search([('is_have_cmp_pr_fr_bom_cron', '=', True)])
        for rec in product_ids:
            _logger.critical("update price from bom for product " + str(rec.id))

            rec.button_bom_cost()

        self.env.cr.commit()


class ProductVariantInherit(models.Model):
    _inherit = 'product.product'

    sector_id = fields.Many2one(comodel_name="stock.sector", string="Sector", related='product_tmpl_id.sector_id')
    is_have_cmp_pr_fr_bom_cron = fields.Boolean(string="Compute Price From BoM Cron")

    def button_bom_cost_cron(self):
        product_ids = self.search([('is_have_cmp_pr_fr_bom_cron', '=', True)])
        for rec in product_ids:
            rec.button_bom_cost()

    # _sql_constraints = [
    #     ('default_code', 'unique (default_code)', "Internal Reference already exists !"),
    # ]
    @api.onchange('default_code')
    def _onchange_default_code(self):
        if not self.default_code:
            return

        domain = [('default_code', '=', self.default_code)]
        if self.id.origin:
            domain.append(('id', '!=', self.id.origin))

        if self.env['product.product'].search(domain, limit=1):
            raise UserError(_("The Internal Reference '%s' already exists.", self.default_code))

            # return {'warning': {
            #     'title': _("Note:"),
            #     'message': _("The Internal Reference '%s' already exists.", self.default_code),
            # }}


class ProductInherit(models.Model):
    _inherit = 'product.template'

    @api.onchange('default_code')
    def _onchange_default_code(self):
        if not self.default_code:
            return

        domain = [('default_code', '=', self.default_code)]
        if self.id.origin:
            domain.append(('id', '!=', self.id.origin))

        if self.env['product.product'].search(domain, limit=1):
            raise UserError(_("The Internal Reference '%s' already exists.", self.default_code))

            # return {'warning': {
            #     'title': _("Note:"),
            #     'message': _("The Internal Reference '%s' already exists.", self.default_code),
            # }}


class MaterialPurchaseRequisitionInherit(models.Model):
    _inherit = 'material.purchase.requisition'

    sector_id = fields.Many2one(comodel_name="stock.sector", string="Sector", required=True)
    count = fields.Integer()
    sector_permission_ids = fields.One2many('sector.permission', compute='_compute_sector_permissions', readonly=True)
    sector_permissions_html = fields.Html(string='Sector Permissions', compute='_compute_sector_permissions_html', readonly=True)

    @api.depends('sector_id')
    def _compute_sector_permissions(self):
        for rec in self:
            rec.sector_permission_ids = self.env['sector.permission'].search([
                ('sector_id', '=', rec.sector_id.id)
            ])
    
    @api.depends('sector_id')
    def _compute_sector_permissions_html(self):
        for rec in self:
            permissions = self.env['sector.permission'].search([
                ('sector_id', '=', rec.sector_id.id),
                ('user_id', '!=', False)
            ])
            
            html = '<table class="table table-bordered table-striped"><thead><tr>'
            html += '<th>Sector</th>'
            html += '<th>User</th>'
            html += '<th>State</th>'
            html += '</tr></thead><tbody>'
            
            for perm in permissions:
                html += '<tr>'
                html += f'<td>{perm.sector_id.name}</td>'
                # Show "No user selected for this sector" instead of False
                user_name = perm.user_id.name if perm.user_id else "No user selected for this sector"
                html += f'<td>{user_name}</td>'
                
                # Determine state based on which approver level is set
                state = ''
                if perm.is_1st_approver:
                    state += '1st Approver, '
                if perm.is_2st_approver:
                    state += '2nd Approver, '
                if perm.is_3st_approver:
                    state += '3rd Approver, '
                if perm.is_4st_approver:
                    state += '4th Approver, '
                if perm.is_5st_approver:
                    state += '5th Approver, '
                if perm.is_6st_approver:
                    state += '6th Approver, '
                if perm.is_7st_approver:
                    state += '7th Approver, '
                if perm.is_8st_approver:
                    state += '8th Approver, '
                if perm.is_9st_approver:
                    state += '9th Approver, '
                if perm.is_10st_approver:
                    state += '10th Approver, '
                
                # Remove trailing comma and space
                if state:
                    state = state[:-2]
                else:
                    state = 'No Approval Rights'
                    
                html += f'<td>{state}</td>'
                html += '</tr>'
            
            html += '</tbody></table>'
            rec.sector_permissions_html = html
            
    state = fields.Selection([
        ('draft', 'New'),
        # ('dept_confirm', 'Waiting Department Approval'),
        # ('ir_approve', 'Waiting IR Approval'),
        ('1st_approval', '1st Approval'),
        ('2st_approval', '2st Approval'),
        ('3st_approval', '3st Approval'),
        ('4st_approval', '4st Approval'),
        ('5st_approval', '5st Approval'),
        ('6st_approval', '6st Approval'),
        ('7st_approval', '7st Approval'),
        ('8st_approval', '8st Approval'),
        ('9st_approval', '9st Approval'),
        ('10st_approval', '10st Approval'),
        ('approve', 'Approved'),
        ('stock', 'Purchase Order/Transfer Created'),
        # ('receive', 'Received'),
        ('cancel', 'Cancelled'),
        ('reject', 'Rejected')],
        default='draft',
        tracking=True,
    )
    is_have_permission = fields.Boolean(compute='_check_is_have_permission')

    @api.depends('state', 'sector_id')
    def _check_is_have_permission(self):
        for rec in self:
            current_user = self.env.user
            rec.is_have_permission = False
            count = 0
            for permission in current_user.sector_permission_ids:
                if rec.sector_id == permission.sector_id and permission.is_1st_approver:
                    count = count + 1
                if rec.sector_id == permission.sector_id and permission.is_2st_approver:
                    count = count + 1
                if rec.sector_id == permission.sector_id and permission.is_3st_approver:
                    count = count + 1
                if rec.sector_id == permission.sector_id and permission.is_4st_approver:
                    count = count + 1
            rec.count = count

            if rec.state == '1st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_1st_approver:
                        rec.is_have_permission = True
            elif rec.state == '2st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_2st_approver:
                        rec.is_have_permission = True

            elif rec.state == '3st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_3st_approver:
                        rec.is_have_permission = True

            elif rec.state == '4st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_4st_approver:
                        rec.is_have_permission = True

            elif rec.state == '5st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_5st_approver:
                        rec.is_have_permission = True

            elif rec.state == '6st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_6st_approver:
                        rec.is_have_permission = True

            elif rec.state == '7st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_7st_approver:
                        rec.is_have_permission = True

            elif rec.state == '8st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_8st_approver:
                        rec.is_have_permission = True

            elif rec.state == '9st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_9st_approver:
                        rec.is_have_permission = True

            elif rec.state == '10st_approval':
                for permission in current_user.sector_permission_ids:
                    if rec.sector_id == permission.sector_id and permission.is_10st_approver:
                        rec.is_have_permission = True

    def button_accept(self):
        for rec in self:
            current_user = self.env.user
            for permission in current_user.sector_permission_ids:
                if rec.sector_id == permission.sector_id and permission.is_1st_approver:
                    rec.is_have_permission = True

            if rec.state == '1st_approval':
                if rec.count == 1:
                    rec.state = 'approve'
                else:
                    rec.state = '2st_approval'
            elif rec.state == '2st_approval':
                if rec.count == 2:
                    rec.state = 'approve'
                else:
                    rec.state = '3st_approval'
            elif rec.state == '3st_approval':
                if rec.count == 3:
                    rec.state = 'approve'
                else:
                    rec.state = '4st_approval'
            elif rec.state == '4st_approval':
                if rec.count == 4:
                    rec.state = 'approve'
                else:
                    rec.state = '5st_approval'

            elif rec.state == '5st_approval':
                if rec.count == 5:
                    rec.state = 'approve'
                else:
                    rec.state = '6st_approval'
            elif rec.state == '6st_approval':
                if rec.count == 6:
                    rec.state = 'approve'
                else:
                    rec.state = '7st_approval'
            elif rec.state == '7st_approval':
                if rec.count == 7:
                    rec.state = 'approve'
                else:
                    rec.state = '8st_approval'
            elif rec.state == '8st_approval':
                if rec.count == 8:
                    rec.state = 'approve'
                else:
                    rec.state = '9st_approval'
            elif rec.state == '9st_approval':
                if rec.count == 9:
                    rec.state = 'approve'
                else:
                    rec.state = '10st_approval'
            elif rec.state == '10st_approval':
                rec.state = 'approve'

    def button_reject(self):
        for rec in self:
            rec.state = 'reject'

    def button_return(self):
        for rec in self:
            if rec.state == '1st_approval':
                rec.state = 'draft'
            elif rec.state == '2st_approval':
                rec.state = '1st_approval'
            elif rec.state == '3st_approval':
                rec.state = '2st_approval'
            elif rec.state == '4st_approval':
                rec.state = '3st_approval'
            elif rec.state == '5st_approval':
                rec.state = '4st_approval'
            elif rec.state == '6st_approval':
                rec.state = '5st_approval'
            elif rec.state == '7st_approval':
                rec.state = '6st_approval'
            elif rec.state == '8st_approval':
                rec.state = '7st_approval'
            elif rec.state == '9st_approval':
                rec.state = '8st_approval'
            elif rec.state == '10st_approval':
                rec.state = '9st_approval'

    def requisition_confirm(self):
        for rec in self:
            manager_mail_template = self.env.ref(
                'material_purchase_requisitions.email_confirm_material_purchase_requistion')
            rec.employee_confirm_id = rec.employee_id.id
            rec.confirm_date = fields.Date.today()
            rec.state = '1st_approval'
            if manager_mail_template:
                manager_mail_template.send_mail(self.id)


class MaterialPurchaseRequisitionLineInherit(models.Model):
    _inherit = 'material.purchase.requisition.line'
    sector_id = fields.Many2one(comodel_name="stock.sector", string="Sector", related='requisition_id.sector_id')
    product_id = fields.Many2one('product.product', string='Product', required=True,
                                 domain="[('sector_id', '=', sector_id)]")


class LandedCostsInherit(models.Model):
    _inherit = 'stock.landed.cost'

    purchase_order_id = fields.Many2one(comodel_name="purchase.order", string="Purchase Order",
                                        domain=[('state', '=', 'purchase')])

    def landed_Cost_po_cron(self):
        landed_cost = self.env['stock.landed.cost'].search([('state', '=', 'done')])
        for lc in landed_cost:
            lc.account_move_id.po_id = lc.purchase_order_id.id
            lc.account_move_id.is_po = True

    def button_validate(self):
        self._check_can_validate()
        cost_without_adjusment_lines = self.filtered(lambda c: not c.valuation_adjustment_lines)
        if cost_without_adjusment_lines:
            cost_without_adjusment_lines.compute_landed_cost()
        if not self._check_sum():
            raise UserError(_('Cost and adjustments lines do not match. You should maybe recompute the landed costs.'))

        for cost in self:
            cost = cost.with_company(cost.company_id)
            move = self.env['account.move']
            move_vals = {
                'journal_id': cost.account_journal_id.id,
                'date': cost.date,
                'ref': cost.name,
                'is_po': True,
                'po_id': cost.purchase_order_id.id,
                'line_ids': [],
                'move_type': 'entry',
            }
            valuation_layer_ids = []
            cost_to_add_byproduct = defaultdict(lambda: 0.0)
            for line in cost.valuation_adjustment_lines.filtered(lambda line: line.move_id):
                remaining_qty = sum(line.move_id.stock_valuation_layer_ids.mapped('remaining_qty'))
                linked_layer = line.move_id.stock_valuation_layer_ids[:1]

                # Prorate the value at what's still in stock
                cost_to_add = (remaining_qty / line.move_id.product_qty) * line.additional_landed_cost
                if not cost.company_id.currency_id.is_zero(cost_to_add):
                    valuation_layer = self.env['stock.valuation.layer'].create({
                        'value': cost_to_add,
                        'unit_cost': 0,
                        'quantity': 0,
                        'remaining_qty': 0,
                        'stock_valuation_layer_id': linked_layer.id,
                        'description': cost.name,
                        'stock_move_id': line.move_id.id,
                        'product_id': line.move_id.product_id.id,
                        'stock_landed_cost_id': cost.id,
                        'company_id': cost.company_id.id,
                    })
                    linked_layer.remaining_value += cost_to_add
                    valuation_layer_ids.append(valuation_layer.id)
                # Update the AVCO
                product = line.move_id.product_id
                if product.cost_method == 'average':
                    cost_to_add_byproduct[product] += cost_to_add
                # Products with manual inventory valuation are ignored because they do not need to create journal entries.
                if product.valuation != "real_time":
                    continue
                # `remaining_qty` is negative if the move is out and delivered proudcts that were not
                # in stock.
                qty_out = 0
                if line.move_id._is_in():
                    qty_out = line.move_id.product_qty - remaining_qty
                elif line.move_id._is_out():
                    qty_out = line.move_id.product_qty
                move_vals['line_ids'] += line._create_accounting_entries(move, qty_out)

            # batch standard price computation avoid recompute quantity_svl at each iteration
            products = self.env['product.product'].browse(p.id for p in cost_to_add_byproduct.keys())
            for product in products:  # iterate on recordset to prefetch efficiently quantity_svl
                if not float_is_zero(product.quantity_svl, precision_rounding=product.uom_id.rounding):
                    product.with_company(cost.company_id).sudo().with_context(disable_auto_svl=True).standard_price += \
                        cost_to_add_byproduct[product] / product.quantity_svl

            move_vals['stock_valuation_layer_ids'] = [(6, None, valuation_layer_ids)]
            # We will only create the accounting entry when there are defined lines (the lines will be those linked to products of real_time valuation category).
            cost_vals = {'state': 'done'}
            if move_vals.get("line_ids"):
                move = move.create(move_vals)
                cost_vals.update({'account_move_id': move.id})
            cost.write(cost_vals)
            if cost.account_move_id:
                move._post()

            if cost.vendor_bill_id and cost.vendor_bill_id.state == 'posted' and cost.company_id.anglo_saxon_accounting:
                all_amls = cost.vendor_bill_id.line_ids | cost.account_move_id.line_ids
                for product in cost.cost_lines.product_id:
                    accounts = product.product_tmpl_id.get_product_accounts()
                    input_account = accounts['stock_input']
                    all_amls.filtered(lambda aml: aml.account_id == input_account and not aml.reconciled).reconcile()

        return True


class LandedCostsInheritLines(models.Model):
    _inherit = 'stock.landed.cost.lines'

    @api.onchange('product_id')
    def onchange_product_id(self):
        self.name = self.product_id.name or ''
        self.split_method = self.product_id.product_tmpl_id.split_method_landed_cost or self.split_method or 'equal'
        self.price_unit = self.product_id.standard_price or 0.0
        accounts_data = self.product_id.product_tmpl_id.get_product_accounts()
        self.account_id = accounts_data['expense']


class StockQuantInherit(models.Model):
    _inherit = 'stock.quant'

    on_way = fields.Float(compute='_check_is_have_on_way', digits='Product Unit of Measure',
                          aggregator='sum')
    not_available = fields.Float(compute='_check_is_have_on_way', digits='Product Unit of Measure',
                                 aggregator='sum')
    partial_available = fields.Float(compute='_check_is_have_on_way', digits='Product Unit of Measure',
                                     aggregator='sum')
    new_available = fields.Float('Available Quantity', compute='_check_is_have_on_way',
                                 digits='Product Unit of Measure',
                                 aggregator='sum')
    sales = fields.Float(compute='_check_is_have_on_way', digits='Product Unit of Measure',
                         aggregator='sum')

    @api.depends('product_id', 'location_id', 'quantity', 'reserved_quantity')
    def _check_is_have_on_way(self):
        for rec in self:
            ready_quantity = 0
            ready_pickings = self.env['stock.picking'].search(
                [('state', 'not in', ('draft', 'done', 'cancel')), ('location_dest_id', '=', rec.location_id.id)])
            waiting_moves = self.env['stock.move'].search([
                ('state', '=', 'confirmed'),
                ('location_id', '=', rec.location_id.id),
                ('product_id', '=', rec.product_id.id),
            ])
            partial_moves = self.env['stock.move'].search([
                ('state', '=', 'partially_available'),
                ('location_id', '=', rec.location_id.id),
                ('product_id', '=', rec.product_id.id),
            ])
            sales = self.env['stock.move'].search([
                ('state', '=', 'done'),
                ('sale_line_id', '!=', False),
                ('location_id', '=', rec.location_id.id),
                ('product_id', '=', rec.product_id.id),
            ])
            for picking in ready_pickings:
                for operation in picking.move_ids_without_package:
                    if operation.product_id == rec.product_id:
                        ready_quantity += operation.product_uom_qty
            rec.on_way = ready_quantity

            rec.not_available = sum(waiting_moves.mapped('product_uom_qty'))
            rec.partial_available = sum(partial_moves.mapped('product_uom_qty'))
            rec.new_available = rec.inventory_quantity_auto_apply - rec.reserved_quantity - rec.not_available
            rec.sales = sum(sales.mapped('sale_line_id.qty_invoiced'))

    @api.model
    def read_group(self, domain, fields, groupby, offset=0, limit=None, orderby=False, lazy=True):
        """ This override is done in order for the grouped list view to display the total value of
        the quants inside a location. This doesn't work out of the box because `value` is a computed
        field.
        """
        if 'on_way' not in fields:
            return super(StockQuantInherit, self).read_group(domain, fields, groupby, offset=offset, limit=limit,
                                                             orderby=orderby, lazy=lazy)
        res = super(StockQuantInherit, self).read_group(domain, fields, groupby, offset=offset, limit=limit,
                                                        orderby=orderby,
                                                        lazy=lazy)
        for group in res:
            if group.get('__domain'):
                quants = self.search(group['__domain'])
                group['on_way'] = sum(quant.on_way for quant in quants)
        return res


class ReturnPickingInherit(models.TransientModel):
    _inherit = 'stock.return.picking'
    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')],
                                  related='picking_id.order_type')

    def _create_return(self):
        """Create the return picking directly without using copy() to avoid relational field issues.
        This implementation creates a new picking directly and manually sets all required fields.
        """
        # Get the original picking
        picking = self.picking_id
        
        # Determine return type and locations
        # Make sure to get valid locations for the return picking
        if picking.picking_type_id.return_picking_type_id:
            return_picking_type = picking.picking_type_id.return_picking_type_id
            # For source location, prefer picking_type default, then the original destination
            location_id = return_picking_type.default_location_src_id or picking.location_dest_id
            # For destination location, prefer picking_type default, then the original source
            location_dest_id = return_picking_type.default_location_dest_id or picking.location_id
        else:
            return_picking_type = picking.picking_type_id
            location_id = picking.location_dest_id  # Return source is original destination
            location_dest_id = picking.location_id  # Return destination is original source
            
        # Ensure we have valid locations
        if not location_id or not location_id.id:
            # Fallback to picking type's default or stock location
            location_id = return_picking_type.default_location_src_id or self.env.ref('stock.stock_location_stock')
            
        if not location_dest_id or not location_dest_id.id:
            # Fallback to picking type's default or customer location
            location_dest_id = return_picking_type.default_location_dest_id or self.env.ref('stock.stock_location_customers')

        # Create the return picking directly
        new_picking_vals = {
            'name': '/',  # Will be assigned by sequence
            'move_ids': [],
            'picking_type_id': return_picking_type.id,
            'state': 'draft',
            'origin': _('Return of %s') % picking.name,
            'location_id': location_id.id,  # Updated variable name
            'location_dest_id': location_dest_id.id,  # Updated variable name
            'move_type': picking.move_type,
            'partner_id': picking.partner_id.id if picking.partner_id else False,
            'company_id': picking.company_id.id,
            'scheduled_date': fields.Datetime.now(),
        }
        
        # Add Fomco-specific fields
        if hasattr(picking, 'order_type'):
            new_picking_vals['order_type'] = picking.order_type
        if hasattr(picking, 'is_no_units_qty'):
            new_picking_vals['is_no_units_qty'] = picking.is_no_units_qty

        # Create the new picking
        new_picking = self.env['stock.picking'].create(new_picking_vals)

        # Create return moves
        for return_line in self.product_return_moves:
            if not return_line.quantity:
                continue
                
            # Prepare move values based on the return line
            move_vals = self._prepare_move_default_values(return_line, new_picking)
            
            # Create the return move
            return_move = self.env['stock.move'].create(move_vals)
            
            # Set the to_refund flag if needed
            # The to_refund flag is no longer directly on the wizard in Odoo 18
            # Instead, we check if it's on the return line or we get it from the wizard's context
            move_orig = return_line.move_id
            if hasattr(return_line, 'to_refund') and return_line.to_refund:
                return_move.to_refund = True
            elif self.env.context.get('to_refund', False):
                return_move.to_refund = True
        
        return new_picking

    def _prepare_picking_default_values(self):
        """Prepare values for the return picking creation.
        This method is adapted for Odoo 18 to handle relational fields properly.
        """
        picking = self.picking_id
        if picking.picking_type_id.return_picking_type_id:
            return_type = picking.picking_type_id.return_picking_type_id
            location = return_type.default_location_src_id or picking.location_dest_id
            location_dest = return_type.default_location_dest_id or picking.location_id
        else:
            return_type = picking.picking_type_id
            location = picking.location_dest_id
            location_dest = picking.location_id

        # Create minimal values for return picking, avoiding problematic fields
        vals = {
            'move_ids': [],  # Empty list for moves, will be populated later
            'picking_type_id': return_type.id,
            'state': 'draft',
            'return_id': picking.id,
            'origin': _('Return of %s') % picking.name,
            'location_id': location.id,
            'location_dest_id': location_dest.id,
            'move_type': picking.move_type,  # Shipping policy
            'priority': picking.priority,
            'company_id': picking.company_id.id,
            'partner_id': picking.partner_id.id if picking.partner_id else False,
            'message_follower_ids': [Command.clear()],  # Explicitly clear followers
        }
        
        # Copy Fomco-specific fields
        if hasattr(picking, 'order_type'):
            vals['order_type'] = picking.order_type
        if hasattr(picking, 'is_no_units_qty'):
            vals['is_no_units_qty'] = picking.is_no_units_qty
            
        return vals

    @api.model
    def _prepare_stock_return_picking_line_vals_from_move(self, stock_move):
        quantity = stock_move.product_qty
        for move in stock_move.move_dest_ids:
            if move.origin_returned_move_id and move.origin_returned_move_id.id == stock_move.id:
                quantity -= move.product_qty
        quantity = float_round(quantity, precision_rounding=stock_move.product_uom.rounding)
        # dimensions = (stock_move.length_sponge / 100) * (stock_move.width_sponge / 100) * (stock_move.height_sponge / 100)
        return {
            'product_id': stock_move.product_id.id,
            'cut_type': stock_move.cut_type,
            'catalogue_no': stock_move.catalogue_no,
            'sponge_note': stock_move.sponge_note,
            'length_sponge': stock_move.length_sponge,
            'width_sponge': stock_move.width_sponge,
            'height_sponge': stock_move.height_sponge,
            'units_qty': stock_move.units_qty,
            'quantity': quantity,
            'move_id': stock_move.id,
            'uom_id': stock_move.product_id.uom_id.id,
        }

    def _prepare_move_default_values(self, return_line, new_picking):
        # Get original move description for use in name field
        original_move_name = return_line.move_id.name or return_line.product_id.display_name
        
        vals = {
            'name': _('Return of %s') % original_move_name,  # Required field in Odoo 18
            'product_id': return_line.product_id.id,
            'product_uom_qty': return_line.quantity,
            'product_uom': return_line.product_id.uom_id.id,
            'picking_id': new_picking.id,
            'state': 'draft',
            'date': fields.Datetime.now(),
            'location_id': return_line.move_id.location_dest_id.id,
            # Use the picking's location_dest_id as we don't have location_id field on the wizard
            'location_dest_id': new_picking.location_id.id,
            'picking_type_id': new_picking.picking_type_id.id,
            'warehouse_id': self.picking_id.picking_type_id.warehouse_id.id,
            'origin_returned_move_id': return_line.move_id.id,
            'procure_method': 'make_to_stock',
            'group_id': self.picking_id.group_id.id,
            # Custom Fomco fields preserved
            'units_qty': return_line.units_qty,
        }
        if return_line.move_id.location_dest_id.usage == 'inventory':
            vals['is_loss_return'] = True
            vals[
                'loss_account_id'] = return_line.move_id.location_dest_id.valuation_in_account_id.id  # return_line.move_id.loss_account_id.id
        return vals


class StockReturnPickingLine(models.TransientModel):
    _inherit = 'stock.return.picking.line'
    cut_type = fields.Selection(string="Cut Type", selection=[('plain', 'Plain'), ('curvy', 'Curvy'), ])
    catalogue_no = fields.Char(string="Catalogue No")
    # dimensions_sponge = fields.Char(string='Dimensions')
    length_sponge = fields.Float(string="Length CM")
    width_sponge = fields.Float(string="Width CM")
    height_sponge = fields.Float(string="Height CM")
    units_qty = fields.Float(string='Units Qty')
    sponge_note = fields.Char(string='Notes')
    product_cloth = fields.Char(string="Cloth")
    product_color = fields.Many2one(comodel_name="product.color", string="Legs")
    product_pin = fields.Many2one(comodel_name="product.pin", string="Pins")
    dimensions_furniture = fields.Char(string="Dimensions")
    note = fields.Char(string="Notes")
    order_type = fields.Selection(string="Sale Order Type",related="move_id.sale_line_id.order_id.order_type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')])

    @api.onchange('length_sponge', 'width_sponge', 'height_sponge', 'units_qty')
    def get_sponge_qty(self):
        dimensions = (self.length_sponge / 100) * (self.width_sponge / 100) * (self.height_sponge / 100)
        self.quantity = dimensions * self.units_qty


class StockBackorderConfirmationInherit(models.TransientModel):
    _inherit = 'stock.backorder.confirmation'

    def process(self):
        # Get the result from the super method to ensure we return any actions
        res = super(StockBackorderConfirmationInherit, self).process()
        pickings_to_validate = self.env.context.get('button_validate_picking_ids')
        if pickings_to_validate:
            pickings_to_validate = self.env['stock.picking'].browse(pickings_to_validate).with_context(
                skip_backorder=True)
            backorder_stock = self.env['stock.picking'].sudo().search([('backorder_id', '=', pickings_to_validate.id)],
                                                                       limit=1)
            if backorder_stock:  # Only process if backorder was created
                for operation in backorder_stock.move_ids_without_package:
                    done_units_qty = 0
                    base_units_qty = 0
                    sale_orders = self.env['sale.order'].search([('name', '=', backorder_stock.origin)], limit=1)
                    for sale_order_line in sale_orders.order_line:
                        if sale_order_line.product_id == operation.product_id and sale_order_line.id == operation.sale_line_id.id:
                            base_units_qty = sale_order_line.units_qty
                    related_pickings = self.env['stock.picking'].search(
                        [('origin', '=', backorder_stock.origin), ('id', '!=', backorder_stock.id)])
                    for old_stock in related_pickings:
                        for last_operation in old_stock.move_ids_without_package:
                            if last_operation.sale_line_id.id == operation.sale_line_id.id:
                                done_units_qty += last_operation.units_qty
                    operation.units_qty = base_units_qty - done_units_qty
        # Return the result from super to ensure UI actions are propagated
        return res


class UpdateOldPicking(models.TransientModel):
    _name = "update.old.picking"

    def update_picking(self):
        model = self._context.get('active_model')
        model_ids = self.env[model].browse(self._context.get('active_ids'))
        for model_id in model_ids:
            model_id.update_old_detailed_operations()


class StockBackorderConfirmation(models.TransientModel):
    _inherit = 'stock.backorder.confirmation'

    def process(self):
        pickings_to_do = self.env['stock.picking']
        pickings_not_to_do = self.env['stock.picking']
        for line in self.backorder_confirmation_line_ids:
            if line.to_backorder is True:
                pickings_to_do |= line.picking_id
            else:
                pickings_not_to_do |= line.picking_id

        for pick_id in pickings_not_to_do:
            moves_to_log = {}
            for move in pick_id.move_ids:
                picked_qty = move._get_picked_quantity()
                if float_compare(move.product_uom_qty,
                                 picked_qty,
                                 precision_rounding=move.product_uom.rounding) > 0:
                    moves_to_log[move] = (picked_qty, move.product_uom_qty)
            pick_id._log_less_quantities_than_expected(moves_to_log)

        pickings_to_validate = self.env.context.get('button_validate_picking_ids')
        if pickings_to_validate:
            pickings_to_validate = self.env['stock.picking'].browse(pickings_to_validate).with_context(
                skip_backorder=True)
            if pickings_not_to_do:
                pickings_to_validate = pickings_to_validate.with_context(
                    picking_ids_not_to_backorder=pickings_not_to_do.ids)
            return pickings_to_validate.button_validate()
        return True
