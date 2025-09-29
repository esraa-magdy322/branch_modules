from odoo import models, fields, api
import logging
_logger = logging.getLogger(__name__)

class StockQuant(models.Model):
    _inherit = 'stock.quant'

    need_qty_in_draft_mo = fields.Float(
        string="Qty Needed in Draft MOs",
        compute="_compute_need_qty_in_draft_mo",
        store=True,
        help="Quantity of this product needed in draft manufacturing orders for this location.",
    )

    @api.depends('product_id', 'location_id')
    def _compute_need_qty_in_draft_mo(self):

        for quant in self:
            _logger.info(f"======quant location_id: {quant.location_id.name} ===product_id: {quant.product_id.id}")

            draft_mos = self.env['mrp.production'].search([('state', '=', 'draft'),
                                                           ('location_src_id', '=', quant.location_id.id)])

            _logger.info(f"========================draft_mos: {draft_mos}")

            component_qty = 0
            for mo in draft_mos:
                _logger.info(f"=draft location_src_id: {mo.location_src_id.name}===product_id: {quant.product_id.name}")

                for move in mo.move_raw_ids:
                    if move.product_id.id == quant.product_id.id:
                        _logger.info(f"========================move.product_qty : {move.product_qty}")

                        component_qty += move.product_uom_qty
            _logger.info(f"========================component_qty : {component_qty}")
            quant.need_qty_in_draft_mo = component_qty

    def calculate_need_qty_in_draft_mo(self):

        for quant in self:
            _logger.info(f"======quant location_id: {quant.location_id.id} ===product_id: {quant.product_id.id}")

            draft_mos = self.env['mrp.production'].search([('state', '=', 'draft'),
                                                           ('location_src_id', '=', quant.location_id.id)])

            _logger.info(f"========================draft_mos: {draft_mos}")

            component_qty = 0
            for mo in draft_mos:
                _logger.info(f"=draft location_src_id: {mo.location_src_id.name}===product_id: {quant.product_id.name}")

                for move in mo.move_raw_ids:
                    if move.product_id.id == quant.product_id.id:
                        _logger.info(f"========================move.product_qty : {move.product_qty}")

                        component_qty += move.product_uom_qty
            _logger.info(f"========================component_qty : {component_qty}")
            quant.need_qty_in_draft_mo = component_qty

    # def calculate_need_qty_in_draft_mo(self):
    #     _logger.info("========================_compute_need_qty_in_draft_mo")
    #     stock_quant = self.env['stock.quant'].search([])
    #     for quant in stock_quant:
    #         _logger.info(f"======quant location_id: {quant.location_id.name} ===product_id: {quant.product_id.id}")
    #
    #         draft_mos = self.env['mrp.production'].search([('state', '=', 'draft'),
    #                                                        ('location_src_id', '=', quant.location_id.id)])
    #
    #         _logger.info(f"========================draft_mos: {draft_mos}")
    #
    #         component_qty = 0
    #         for mo in draft_mos:
    #             _logger.info(f"=draft location_src_id: {mo.location_src_id.name}===product_id: {quant.product_id.name}")
    #
    #             for move in mo.move_raw_ids:
    #                 if move.product_id.id == quant.product_id.id:
    #                     _logger.info(f"========================move.product_qty : {move.product_qty}")
    #
    #                     component_qty += move.product_uom_qty
    #         _logger.info(f"========================component_qty : {component_qty}")
    #         quant.need_qty_in_draft_mo = component_qty
    #
