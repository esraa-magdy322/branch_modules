# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from collections import defaultdict


class MrpProductionInherit(models.Model):
    _inherit = 'mrp.production'

    name = fields.Char(
        'Reference', copy=False, readonly=False, default=lambda x: _('New'))
    cut_type = fields.Selection(string="Cut Type", selection=[('plain', 'Plain'), ('curvy', 'Curvy'), ])
    catalogue_no = fields.Char(string="Catalogue No")
    # dimensions_sponge = fields.Char(string='Dimensions')
    mrp_start_date = fields.Date(string="MRP Start Date")
    length_sponge = fields.Float(string="Length CM")
    width_sponge = fields.Float(string="Width CM")
    height_sponge = fields.Float(string="Height CM")
    units_qty = fields.Float(string='Units Qty')
    sponge_note = fields.Char(string='Notes')
    product_cloth = fields.Char(string="Cloth")
    product_color = fields.Many2one(comodel_name="product.color", string="Legs")
    product_pin = fields.Many2one(comodel_name="product.pin", string="Pins")
    dimensions_furniture = fields.Char(string="Dimensions")
    minaged_ids = fields.One2many(comodel_name="minaged.details", inverse_name="mrp_id")
    note = fields.Char(string="Notes")
    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')])
    partner_id = fields.Many2one(
        'res.partner', string='Customer', readonly=True,
        required=False, change_default=True, index=True, tracking=True,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]", )

    commitment_date = fields.Datetime('Delivery Date',
                                      help="This is the delivery date promised to the customer. "
                                           "If set, the delivery order will be scheduled based on "
                                           "this date rather than product lead times.")
    sale_order_count = fields.Integer(string='Sale Order Count', compute='_compute_sale_order_count', default=0)

    @api.constrains('product_id', 'move_raw_ids')
    def _check_production_lines(self):
        for production in self:
            for move in production.move_raw_ids:
                if production.product_id == move.product_id:
                    pass
                    # raise ValidationError(
                    #     _("The component %s should not be the same as the product to produce.") % production.product_id.display_name)

    @api.onchange('units_qty')
    def get_sponge_qty(self):
        dimensions = (self.length_sponge / 100) * (self.width_sponge / 100) * (self.height_sponge / 100)
        if self.units_qty > 0:
            self.product_qty = dimensions * self.units_qty

    def action_cancel(self):
        """ Cancels production order, unfinished stock moves and set procurement
        orders in exception """
        self._action_cancel()
        return True

    def _action_cancel(self):
        documents_by_production = {}
        for production in self:
            documents = defaultdict(list)
            for move_raw_id in self.move_raw_ids.filtered(lambda m: m.state not in ('done', 'cancel')):
                iterate_key = self._get_document_iterate_key(move_raw_id)
                if iterate_key:
                    document = self.env['stock.picking']._log_activity_get_documents(
                        {move_raw_id: (move_raw_id.product_uom_qty, 0)}, iterate_key, 'UP')
                    for key, value in document.items():
                        documents[key] += [value]
            if documents:
                documents_by_production[production] = documents
            # log an activity on Parent MO if child MO is cancelled.
            finish_moves = production.move_finished_ids.filtered(lambda x: x.state not in ('done', 'cancel'))
            if finish_moves:
                production._log_downside_manufactured_quantity(
                    {finish_move: (production.product_uom_qty, 0.0) for finish_move in finish_moves}, cancel=True)

        self.workorder_ids.filtered(lambda x: x.state not in ['done', 'cancel']).action_cancel()
        finish_moves = self.move_finished_ids.filtered(lambda x: x.state not in ('done', 'cancel'))
        raw_moves = self.move_raw_ids.filtered(lambda x: x.state not in ('done', 'cancel'))
        (finish_moves | raw_moves)._action_cancel()
        picking_ids = self.picking_ids.filtered(lambda x: x.state not in ('done', 'cancel'))
        picking_ids.action_cancel()

        for production, documents in documents_by_production.items():
            filtered_documents = {}
            for (parent, responsible), rendering_context in documents.items():
                if not parent or parent._name == 'stock.picking' and parent.state == 'cancel' or parent == production:
                    continue
                filtered_documents[(parent, responsible)] = rendering_context
            production._log_manufacture_exception(filtered_documents, cancel=True)

        # In case of a flexible BOM, we don't know from the state of the moves if the MO should
        # remain in progress or done. Indeed, if all moves are done/cancel but the quantity produced
        # is lower than expected, it might mean:
        # - we have used all components but we still want to produce the quantity expected
        # - we have used all components and we won't be able to produce the last units
        #
        # However, if the user clicks on 'Cancel', it is expected that the MO is either done or
        # canceled. If the MO is still in progress at this point, it means that the move raws
        # are either all done or a mix of done / canceled => the MO should be done.
        self.filtered(lambda p: p.state not in ['done', 'cancel'] and p.bom_id.consumption == 'flexible').write(
            {'state': 'done'})

        return True

    def action_confirm(self):
        for i in self.move_raw_ids:
            if not i.product_id.active:
                raise ValidationError(_('Components %s is not active ') % i.product_id.name)
        return super(MrpProductionInherit, self).action_confirm()

    def _compute_sale_order_count(self):
        for production in self:
            production.sale_order_count = 1 if production.sale_id else 0


class MinagedDetails(models.Model):
    _name = 'minaged.details'
    _rec_name = 'minaged_id'
    minaged_id = fields.Many2one(comodel_name="hr.employee", string="El Minaged", required=True)
    mrp_id = fields.Many2one(comodel_name="mrp.production", string="MRP Order")
    product_id = fields.Many2one('product.product', 'Product', related='mrp_id.product_id')
    no_of_meters = fields.Float(string="Meter", required=True)
    date_start = fields.Datetime('Start', related='mrp_id.date_start')
    product_qty = fields.Float('Quantity', related='mrp_id.product_qty')
    order_type = fields.Selection(string="Sale Order Type", related='mrp_id.order_type')
