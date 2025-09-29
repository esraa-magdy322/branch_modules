# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from odoo.tools import formatLang


class AccountAsset(models.Model):
    _inherit = 'account.asset'

    non_deductible_tax_val = fields.Monetary(string="Non Deductible Tax Value", compute="_compute_non_deductible_tax_value", store=True, readonly=True)
    
    # Add asset_type field for Odoo 15 compatibility
    asset_type = fields.Selection([
        ('sale', 'Sale: Revenue Recognition'), 
        ('purchase', 'Purchase: Asset'), 
        ('expense', 'Deferred Expense')
    ], compute='_compute_asset_type', store=True, index=True, copy=True, string='Asset Type')

    @api.depends('original_move_line_ids')
    def _compute_non_deductible_tax_value(self):
        for record in self:
            record.non_deductible_tax_val = 0.0
            for line in record.original_move_line_ids:
                if line.non_deductible_tax_value:
                    account = line.account_id
                    auto_create_multi = account.create_asset != 'no' and account.multiple_assets_per_line
                    quantity = line.quantity if auto_create_multi else 1
                    record.non_deductible_tax_val += record.currency_id.round(line.non_deductible_tax_value / quantity)

    @api.depends('original_move_line_ids', 'original_move_line_ids.account_id', 'non_deductible_tax_val')
    def _compute_value(self):
        super()._compute_value()
        for record in self:
            if record.non_deductible_tax_val:
                record.original_value += record.non_deductible_tax_val

    def validate(self):
        super().validate()
        for record in self:
            if record.account_asset_id.create_asset == 'no':
                record._post_non_deductible_tax_value()

    def _post_non_deductible_tax_value(self):
        # If the asset has a non-deductible tax, the value is posted in the chatter to explain why
        # the original value does not match the related purchase(s).
        if self.non_deductible_tax_val:
            currency = self.env.company.currency_id
            msg = _('A non deductible tax value of %s was added to %s\'s initial value of %s',
                    formatLang(self.env, self.non_deductible_tax_val, currency_obj=currency),
                    self.name,
                    formatLang(self.env, self._get_related_purchase_value(self), currency_obj=currency))
            self.message_post(body=msg)

    @api.depends('original_move_line_ids')
    @api.depends_context('asset_type')
    def _compute_asset_type(self):
        """Compute asset type based on related account type - Odoo 15 compatibility"""
        for record in self:
            if not record.asset_type and 'asset_type' in self.env.context:
                record.asset_type = self.env.context['asset_type']
            if not record.asset_type and record.original_move_line_ids:
                account = record.original_move_line_ids.account_id
                if hasattr(account, 'asset_type') and account.asset_type:
                    record.asset_type = account.asset_type
                else:
                    # Fallback logic based on account_type
                    if account.account_type in ('asset_fixed', 'asset_non_current'):
                        record.asset_type = 'purchase'
                    elif account.account_type in ('liability_current', 'liability_non_current'):
                        record.asset_type = 'sale'
                    elif account.account_type in ('asset_current', 'asset_prepayments'):
                        record.asset_type = 'expense'
                    else:
                        record.asset_type = 'purchase'  # Default fallback
