from odoo import api, fields, models, _
from odoo.exceptions import UserError


class MtoWizard(models.TransientModel):
    _name = 'mto.wizard'
    _description = 'MTO Wizard'

    operation_type_id = fields.Many2one(comodel_name='stock.picking.type',
                                        string='Operation Type', domain=[('code', '=', 'mrp_operation')])
    product_ids_domain = fields.Many2many(comodel_name="product.product", relation="relation2", column1="col3",
                                          column2="col4")
    product_ids = fields.Many2many(comodel_name="product.product", relation="relation1", column1="col1", column2="col2",
                                   string="Products")

    def generate_mo(self):
        vals = {}
        active_id = self.env.context.get('active_id')
        sale_order = self.env['sale.order'].browse(active_id)

        for line in sale_order.order_line:
            mrp_qty = 0
            for mrp in sale_order.mo_ids:
                if line.id == mrp.sale_line_id.id:
                    mrp_qty += mrp.product_qty
            for product in self.product_ids:
                if product.id == line.product_id.id:
                    bom = self.env['mrp.bom']._bom_find(line.product_id, picking_type=self.operation_type_id, company_id=sale_order.company_id.id, bom_type='normal')[line.product_id]
                    # if bom:
                        # bom.product_qty = line.product_uom_qty
                    if (line.product_uom_qty-mrp_qty) > 0:
                        mo = self.env['mrp.production'].create({
                            'product_id': line.product_id.id,
                            'partner_id': sale_order.partner_id.id,
                            'product_uom_id': line.product_id.uom_id.id,
                            'picking_type_id': self.operation_type_id.id,
                            'sale_id': sale_order.id,
                            'sale_line_id': line.id,
                            'origin': sale_order.name,
                            'bom_id': bom.id,
                            'product_qty': round((line.product_uom_qty-mrp_qty), 4),
                            # 'analytic_account_id': sale_order.analytic_account_id.id,
                            'order_type': sale_order.order_type,
                            'commitment_date': sale_order.commitment_date,
                            'location_src_id': self.operation_type_id.default_location_src_id.id,
                            'location_dest_id': self.operation_type_id.default_location_dest_id.id,
                        })
                        if sale_order.order_type == 'sponge':
                            vals = self.update_sponge_details(line)

                        elif sale_order.order_type == 'furniture':
                            vals = self.update_furniture_details(line)

                        mo.write(vals)
                        mo._onchange_bom_id()
                        # mo._onchange_move_finished_product()
                        # mo._onchange_move_finished()
                        mo._onchange_producing()
                        # mo._onchange_move_raw()
                        # mo._onchange_product_qty()

                    
    def update_sponge_details(self, line):
        return {
            'cut_type': line.cut_type,
            'catalogue_no': line.catalogue_no,
            'length_sponge': line.length_sponge,
            'width_sponge': line.width_sponge,
            'height_sponge': line.height_sponge,
            'units_qty': line.units_qty,
            'sponge_note': line.sponge_note,
        }

    def update_furniture_details(self, line):
        return {
            'product_cloth': line.product_cloth,
            'product_color': line.product_color,
            'product_pin': line.product_pin,
            'dimensions_furniture': line.dimensions_furniture,
            'note': line.note,
        }
