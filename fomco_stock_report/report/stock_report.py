# -*- coding: utf-8 -*-

from odoo import api, models


class FomcoStockReport(models.AbstractModel):
    _name = 'report.fomco_stock_report.fomco_report_delivery'
    _description = 'Fomco Delivery Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['stock.picking'].browse(docids)
        return {
            'doc_ids': docids,
            'doc_model': 'stock.picking',
            'docs': docs,
            'o': docs[0] if docs else None,  # Pass the first document as 'o' for backward compatibility
        }


class FomcoStockReport3(models.AbstractModel):
    _name = 'report.fomco_stock_report.fomco_report_delivery3'
    _description = 'Fomco Serial Delivery Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['stock.picking'].browse(docids)
        return {
            'doc_ids': docids,
            'doc_model': 'stock.picking',
            'docs': docs,
            'o': docs[0] if docs else None,  # Pass the first document as 'o' for backward compatibility
        }


class FomcoStockReportStock(models.AbstractModel):
    _name = 'report.fomco_stock_report.fomco_report_stock'
    _description = 'Fomco Stock Report'

    @api.model
    def _get_report_values(self, docids, data=None):
        docs = self.env['stock.picking'].browse(docids)
        return {
            'doc_ids': docids,
            'doc_model': 'stock.picking',
            'docs': docs,
            'o': docs[0] if docs else None,  # Pass the first document as 'o' for backward compatibility
        }
