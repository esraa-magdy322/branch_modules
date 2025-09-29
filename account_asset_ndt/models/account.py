# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _


class AccountAccount(models.Model):
    _inherit = 'account.account'

    # Add asset_type field for Odoo 15 compatibility
    asset_type = fields.Selection([
        ('sale', 'Deferred Revenue'), 
        ('expense', 'Deferred Expense'), 
        ('purchase', 'Asset')
    ], compute='_compute_asset_type', store=True, string='Asset Type')

    @api.depends('account_type')
    def _compute_asset_type(self):
        """Compute asset type based on account type - Odoo 15 compatibility"""
        for record in self:
            if record.auto_generate_asset():
                record.asset_type = 'purchase'
            elif record.auto_generate_deferred_revenue():
                record.asset_type = 'sale'
            elif record.auto_generate_deferred_expense():
                record.asset_type = 'expense'
            else:
                record.asset_type = False

    def auto_generate_asset(self):
        """Check if account can generate fixed assets"""
        return self.account_type in ('asset_fixed', 'asset_non_current')

    def auto_generate_deferred_revenue(self):
        """Check if account can generate deferred revenue assets"""
        return self.account_type in ('liability_current', 'liability_non_current', 'income', 'income_other')

    def auto_generate_deferred_expense(self):
        """Check if account can generate deferred expense assets"""
        return self.account_type in ('asset_current', 'asset_prepayments')

    @api.depends('account_type')
    def _compute_can_create_asset(self):
        """Override to include deferred revenue/expense accounts - Odoo 15 compatibility"""
        for record in self:
            # Include original logic for fixed assets
            can_create_fixed = record.account_type in ('asset_fixed', 'asset_non_current')
            # Add deferred revenue/expense logic
            can_create_deferred = record.auto_generate_deferred_revenue() or record.auto_generate_deferred_expense()
            
            record.can_create_asset = can_create_fixed or can_create_deferred
            
            # Set appropriate form view based on asset type
            if record.auto_generate_deferred_revenue():
                record.form_view_ref = 'account_asset_ndt.view_account_asset_revenue_form'
            elif record.auto_generate_deferred_expense():
                record.form_view_ref = 'account_asset_ndt.view_account_asset_expense_form'
            else:
                record.form_view_ref = 'account_asset.view_account_asset_form'
