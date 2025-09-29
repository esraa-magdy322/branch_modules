from odoo import fields, models

class srResUsers(models.Model):
    _inherit = 'res.users'
    discount_limit = fields.Float(string="Assign Discount Limit")
