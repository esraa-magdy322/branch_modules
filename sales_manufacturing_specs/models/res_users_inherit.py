from odoo import models, fields, api, _


class ResUsersInherit(models.Model):
    _inherit = 'res.users'
    
    warehouse_ids = fields.Many2many(comodel_name="stock.warehouse", string="Warehouses")
    journal_ids = fields.Many2many(comodel_name="account.journal", string="Journals", domain=[('type', '=', 'sale')])

    def _get_default_warehouse_id(self):
        if self.property_warehouse_id:
            return self.property_warehouse_id
        if self.warehouse_ids:
            for rec in self.warehouse_ids.search([('company_id', '=', self.env.company.id), ('id', 'in', self.warehouse_ids.ids)], limit=1):
                return rec
        # !!! Any change to the following search domain should probably
        # be also applied in sale_stock/models/sale_order.py/_init_column.
        return self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)], limit=1)

    def _get_warehouse_domain(self):
        list = []
        if self.warehouse_ids:
            for rec in self.warehouse_ids:
                list.append(rec.id)
        if list:
            domain = [('id', 'in', list)]
        else:
            x = self.env['stock.warehouse'].search([('company_id', '=', self.env.company.id)]).ids
            domain = [('id', 'in', x)]
        return domain


    #
    def _get_default_journal_id(self):

        if self.journal_ids:
            journals = self.journal_ids.search([('company_id', '=', self.env.company.id), ('id', 'in', self.journal_ids.ids)])
            if journals:
                return journals.ids
            # for rec in self.journal_ids.search([('company_id', '=', self.env.company.id), ('id', 'in', self.journal_ids.ids)], limit=1):
            #     return rec
        # !!! Any change to the following search domain should probably
        # be also applied in sale_stock/models/sale_order.py/_init_column.
        # return self.env['account.journal'].search([('company_id', '=', self.env.company.id)], limit=1)
        return False
