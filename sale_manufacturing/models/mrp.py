# -*- coding: utf-8 -*-
from odoo import api, fields, models
from collections import defaultdict
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare, float_round, float_is_zero, format_datetime
from odoo.tools.misc import OrderedSet, format_date, groupby as tools_groupby

from odoo.addons.stock.models.stock_move import PROCUREMENT_PRIORITIES


class ExtendMRP(models.Model):
    _inherit = 'mrp.production'

    sale_id = fields.Many2one(comodel_name='sale.order', string='Source')
    is_partner = fields.Boolean(string='Partner' ,compute='onchange_partner', store=True)
    sale_line_id = fields.Many2one(comodel_name='sale.order.line')
    _sql_constraints = [
        ('name_uniq', 'unique(name, company_id)', 'Reference must be unique per Company!'),
        ('qty_positive', 'check (1=1)', 'The quantity to produce must be positive!'),
    ]

    @api.onchange('bom_id')
    def _onchange_bom_id(self):
        if not self.product_id and self.bom_id:
            self.product_id = self.bom_id.product_id or self.bom_id.product_tmpl_id.product_variant_ids[:1]
        # self.product_qty = self.bom_id.product_qty or 1.0
        self.product_uom_id = self.bom_id and self.bom_id.product_uom_id.id or self.product_id.uom_id.id
        self.move_raw_ids = [(2, move.id) for move in self.move_raw_ids.filtered(lambda m: m.bom_line_id)]
        self.move_finished_ids = [(2, move.id) for move in self.move_finished_ids]
        self.picking_type_id = self.bom_id.picking_type_id or self.picking_type_id

    @api.depends('sale_id')
    def onchange_partner(self):
        for rec in self:
            rec.partner_id = rec.sale_id.partner_id.id
            rec.is_partner = True


class ExtendMRPBOM(models.Model):
    _inherit = 'mrp.bom'

    # _sql_constraints = [
    #     ('qty_positive', 'check (product_qty < 0)', 'The quantity to produce must be positive!'),
    # ]
