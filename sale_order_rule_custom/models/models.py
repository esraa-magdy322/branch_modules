#
# from odoo import models, fields, api
#
#
# class sale_order_rule_custom(models.Model):
#     _name = 'sale_order_rule_custom.sale_order_rule_custom'
#     _description = 'sale_order_rule_custom.sale_order_rule_custom'
#
#     name = fields.Char()
#     value = fields.Integer()
#     value2 = fields.Float(compute="_value_pc", store=True)
#     description = fields.Text()
#
#     @api.depends('value')
#     def _value_pc(self):
#         for record in self:
#             record.value2 = float(record.value) / 100
#
