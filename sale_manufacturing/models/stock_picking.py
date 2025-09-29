# -*- coding: utf-8 -*-
from odoo import api, fields, models


class ExtendStockPicking(models.Model):
    _inherit = 'stock.picking'

    mrp_status = fields.Selection(string="MRP Status",
                                  selection=[('done', 'Done'), ('partial', 'Partial'), ('none', 'None')],related='sale_id.mrp_status')

    # Add the missing deferred revenue status field that was referenced in Studio customization
    x_studio_deferred_revenue_status = fields.Selection(
        string="Deferred Revenue Status",
        selection=[('done', 'Closed'), ('partial', 'Partial'), ('none', 'None')],
        related='sale_id.deferred_revenue_status',
        readonly=True,
        help="Deferred revenue status from the related sale order"
    )
