from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    final_price = fields.Float(string='Final Price', compute='_compute_tax', tracking=True, store=True)

    @api.depends("list_price", 'final_price')
    def _compute_tax(self):
        for record in self:
            record.final_price = record.list_price * 1.15

    def action_print_product_barcode(self):
        return self.env.ref('barcode_tax_price.action_report_product_barcode').report_action(self)

