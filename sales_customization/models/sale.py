# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    commitment_date = fields.Datetime(default=fields.Datetime.now)
    readonly_salesperson = fields.Boolean(compute='_get_fields_groups')
    readonly_delivery_date = fields.Boolean(compute='_get_fields_groups')
    readonly_warehouse = fields.Boolean(compute='_get_fields_groups')

    @api.depends_context('uid')
    def _get_fields_groups(self):
        for rec in self:
            rec.readonly_warehouse = not self.env.user.has_group('sales_customization.sale_update_warehouse_group')
            rec.readonly_salesperson = not self.env.user.has_group('sales_customization.sale_update_salesperson_group')
            rec.readonly_delivery_date = not self.env.user.has_group(
                'sales_customization.sale_update_delivery_date_group')

    def get_warehouse_domain(self):
        if self.partner_id.city_id:
            return [('company_id', 'in', [self.env.company.id, False]),
                    ('states_ids', 'in', self.partner_id.state_id.id)]
        return []

    def action_confirm(self):
        for order in self:
            if order.warehouse_id.max_delivery_date > 0:
                orders_count = self.env['sale.order'].search_count([
                    ('id', '!=', order.id),
                    ('warehouse_id', '=', order.warehouse_id.id),
                    ('commitment_date', '>=', order.commitment_date.date()),
                    ('commitment_date', '<=', order.commitment_date.date()),
                ])
                if orders_count >= order.warehouse_id.max_delivery_date:
                    raise ValidationError(_("Sorry, warehouse has maximum number of delivery for delivery date"))
        return super().action_confirm()

    @api.onchange('user_id')
    def onchange_user_id(self):
        # super().onchange_user_id()
        if self.partner_id and self.partner_id.state_id not in self.user_id._get_default_warehouse_id().states_ids:
            return {
                'warning': {
                    'title': _("Warehouse"),
                    'message': _("Warehouse selected by salesperson is not matched with partner state"),
                }
            }

    @api.onchange('partner_id')
    def _set_warehouse_domain_onchange(self):
        if self.partner_id:
            self.warehouse_id = self.env['stock.warehouse'].search([
                ('company_id', 'in', [self.env.company.id, False]),
                ('states_ids', 'in', self.partner_id.state_id.id)
            ], limit=1)
            return {
                'domain': {
                    'warehouse_id': self.get_warehouse_domain()
                }
            }

    @api.constrains('commitment_date')
    def _check_commitment_date_day(self):
        for rec in self:
            if rec.commitment_date and rec.commitment_date.weekday() == 4:
                raise ValidationError(_("Sorry, select friday on deliver date is not supported"))
