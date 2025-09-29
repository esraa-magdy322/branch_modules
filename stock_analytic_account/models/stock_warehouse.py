from odoo import api, fields, models, _


class ExtendStockWarehouse(models.Model):
    _inherit = 'stock.warehouse'

    account_analytic_id = fields.Many2one('account.analytic.account', string='Analytic Account')
