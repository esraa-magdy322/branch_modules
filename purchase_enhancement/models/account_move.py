from odoo import models, fields


class ExtendAccountMove(models.Model):
    _inherit = 'account.move'

    purchase_order_type = fields.Selection(string='Purchase Order Type',
                                           selection=[('local', 'Local'),
                                                      ('import', 'Import'),
                                             ('internal', 'Internal')])
    purchase_order_id = fields.Many2one(comodel_name="purchase.order", string="Purchase Order",
                                        domain=[('state', '=', 'purchase')])


class ExtendAccountJournal(models.Model):
    _inherit = 'account.journal'

    order_type = fields.Selection(string='Purchase Order Type',
                                  selection=[('local', 'Local'),
                                             ('import', 'Import'),
                                             ('internal', 'Internal')])