from odoo import api, fields, models


class Warehouse(models.Model):
    _inherit = 'stock.warehouse'

    max_delivery_date = fields.Integer()
    states_ids = fields.Many2many('res.country.state')
