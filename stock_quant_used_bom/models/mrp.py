from odoo import models, api
import logging
_logger = logging.getLogger(__name__)


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    def write(self, vals):
        if "state" in vals and vals.get("state") == 'confirmed':
            for move in self.move_raw_ids:
                quant = self.env['stock.quant'].search([('product_id', '=', move.product_id.id),
                                                        ('location_id', '=', move.location_id.id)])
                quant.need_qty_in_draft_mo -= move.product_qty
        return super(MrpProduction, self).write(vals)

    @api.model
    def create(self, vals):
        _logger.info(f"=====================>>create {vals}")
        res = super(MrpProduction, self).create(vals)
        if res.state == 'draft':
            for move in res.move_raw_ids:
                quant = self.env['stock.quant'].search([('product_id', '=', move.product_id.id),
                                                        ('location_id', '=', move.location_id.id)])
                quant.need_qty_in_draft_mo += move.product_qty
        return res
