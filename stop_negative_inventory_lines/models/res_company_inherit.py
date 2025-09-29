from odoo import api, fields, models, _


class res_company_inherit(models.Model):
    _inherit = 'res.company'


    allow_negative_inventory_valuation_lines = fields.Boolean('Allow Negative Inventory Valuation')