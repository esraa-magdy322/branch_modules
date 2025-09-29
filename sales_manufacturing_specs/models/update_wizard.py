from odoo import models, fields, api, _


class UpdateWizard(models.TransientModel):
    _name = 'update.wizard'
    product_cloth = fields.Char(string="Cloth")
    product_color = fields.Many2one(
        comodel_name="product.color", string="Legs")
    product_pin = fields.Many2one(comodel_name="product.pin", string="Pins")
    dimensions_furniture = fields.Char(string="Dimensions")
    note = fields.Char(string="Notes")
    line_id = fields.Many2one(comodel_name="sale.order.line")

    def update_mrp(self):
        mrp_production_ids = self.line_id.order_id.mo_ids
        order_line = self.env['sale.order.line'].search([('id', '=', self.line_id.id)])
        line_data = {
                'product_cloth': self.product_cloth,
                'product_color': self.product_color,
                'product_pin': self.product_pin,
                'dimensions_furniture': self.dimensions_furniture,
                'note': self.note
            }
        order_line.write(line_data)
        for mo in mrp_production_ids:
            mrp = self.env['mrp.production'].search([('id', '=', mo.id)])
            if self.line_id.product_id == mrp.product_id and self.line_id.product_uom_qty == mrp.product_qty:
                mrp.product_cloth = self.product_cloth
                mrp.product_color = self.product_color
                mrp.product_pin = self.product_pin
                mrp.dimensions_furniture = self.dimensions_furniture
                mrp.note = self.note