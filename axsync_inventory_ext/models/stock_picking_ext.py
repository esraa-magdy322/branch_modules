# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.import time
# from odoo import SUPERUSER_ID, _, api, fields, models
# from odoo.tools import DEFAULT_SERVER_DATETIME_FORMA

import time
from odoo import SUPERUSER_ID, _, api, fields, models
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT

class PickingTypeExt(models.Model):
    _inherit = "stock.picking.type"

    count_picking_draft = fields.Integer(compute='_compute_picking_count')


    def _compute_picking_count(self):
        domains = {
            'count_picking_draft': [('state', '=', 'draft')],
            'count_picking_waiting': [('state', 'in', ('confirmed', 'waiting'))],
            'count_picking_ready': [('state', '=', 'assigned')],
            'count_picking': [('state', 'in', ('assigned', 'waiting', 'confirmed'))],
            'count_picking_late': [('scheduled_date', '<', time.strftime(DEFAULT_SERVER_DATETIME_FORMAT)), ('state', 'in', ('assigned', 'waiting', 'confirmed'))],
            'count_picking_backorders': [('backorder_id', '!=', False), ('state', 'in', ('confirmed', 'assigned', 'waiting'))],
        }
        for field in domains:
            data = self.env['stock.picking'].read_group(domains[field] +
                [('state', 'not in', ('done', 'cancel')), ('picking_type_id', 'in', self.ids)],
                ['picking_type_id'], ['picking_type_id'])
            count = {
                x['picking_type_id'][0]: x['picking_type_id_count']
                for x in data if x['picking_type_id']
            }
            for record in self:
                record[field] = count.get(record.id, 0)

    def get_action_picking_tree_draft(self):
        """
        ** =================================================================================================**
        ** Returns the action for the draft stock picking tree view.                                        **
        ** **  NOTE    ** ('_get_action') this is source method i just call it from here                    **
        ** The function calls the `_get_action` method to retrieve the action based on the name of the view.**
        **==================================================================================================**
        """
        return self._get_action('axsync_inventory_ext.action_picking_tree_draft')
