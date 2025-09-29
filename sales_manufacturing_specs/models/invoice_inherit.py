from odoo import models, fields, api, _
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError
from odoo.osv import expression
from collections import defaultdict


class AccountMoveInherit(models.Model):
    _inherit = 'account.move'

    po_id = fields.Many2one(comodel_name='purchase.order', string='Purchase order', compute='compute_po_id', store=True,
                            readonly=True)
    is_po = fields.Boolean(string='Is Po', default=False)
    # analytic_tags_line = fields.Many2many(comodel_name='account.analytic.tag', compute="get_lines_tags", store=True)
    # check_tag = fields.Boolean(compute='action_get_tag_info')

    # @api.depends('invoice_line_ids','name','partner_id')
    # def action_get_tag_info(self):
    #     for rec in self:
    #         rec.check_tag = False
    #         rec.get_lines_tags()

    # @api.depends('invoice_line_ids','name','partner_id')
    # def get_lines_tags(self):
    #     print("/////////////////////////")
    #     tags = []
    #     self.analytic_tags_line = []
    #     if self.invoice_line_ids:
    #         for i in self.invoice_line_ids:
    #             if i.analytic_tag_ids:
    #                 for j in i.analytic_tag_ids:
    #                     tags.append(j._origin.id)
    #     tags = list(dict.fromkeys(tags))
    #     self.analytic_tags_line = [(6, 0, tags)]

    @api.depends('landed_costs_ids')
    def compute_po_id(self):
        for rec in self:
            landed_cost = self.env['stock.landed.cost'].search([('vendor_bill_id', '=', rec.id)], limit=1)
            # print("===========\n\n", )
            if landed_cost:
                rec.po_id = landed_cost.purchase_order_id.id
                rec.is_po = True

    @api.model
    def _search_default_journal(self):
        journal_types = self._get_valid_journal_types()
        company_id = self._context.get('default_company_id', self.env.company.id)
        domain = [('company_id', '=', company_id), ('type', 'in', journal_types)]

        journal = None
        if self._context.get('default_currency_id'):
            currency_domain = domain + [('currency_id', '=', self._context['default_currency_id'])]
            journal = self.env['account.journal'].search(currency_domain, limit=1)

        if not journal:
            # Check user's default journal, but ONLY if it matches the required journal types
            if self.env.user._get_default_journal_id() and self._context.get('default_move_type') in (
                    'out_invoice', 'out_refund', 'out_receipt'):
                journal_ids = self.env.user._get_default_journal_id()
                # Important: Add the journal type constraint to ensure we only select the right type
                default_domain = domain + [('id', 'in', journal_ids), ('type', 'in', journal_types)]
                journal = self.env['account.journal'].search(default_domain, limit=1)
            
            # If still no journal found, search without user preference
            if not journal:
                journal = self.env['account.journal'].search(domain, limit=1)

        if not journal:
            company = self.env['res.company'].browse(company_id)

            error_msg = _(
                "No journal could be found in company %(company_name)s for any of those types: %(journal_types)s",
                company_name=company.display_name,
                journal_types=', '.join(journal_types),
            )
            raise UserError(error_msg)

        return journal

    def _build_no_journal_error_msg(self, company_name, journal_types):
        return _(
            "No journal could be found in company %(company_name)s for any of those types: %(journal_types)s",
            company_name=company_name,
            journal_types=', '.join(journal_types),
        )

    @api.depends('company_id', 'invoice_filter_type_domain')
    def _compute_suitable_journal_ids(self):
        for m in self:
            # Default journal type based on invoice type
            if m.move_type in ('out_invoice', 'out_refund', 'out_receipt'):
                journal_type = 'sale'
            elif m.move_type in ('in_invoice', 'in_refund', 'in_receipt'):
                journal_type = 'purchase'
            else:
                journal_type = m.invoice_filter_type_domain or 'general'
                
            company_id = m.company_id.id or self.env.company.id
            
            # If user has specific journals assigned, only use those
            if self.env.user.journal_ids and m.move_type in ('out_invoice', 'out_refund', 'out_receipt'):
                user_journals = self.env.user.journal_ids.filtered(lambda j: j.company_id.id == company_id and j.type == journal_type)
                if user_journals:
                    m.suitable_journal_ids = user_journals
                    continue
            
            # Otherwise search for appropriate journals
            domain = [
                ('company_id', '=', company_id),
                ('type', '=', journal_type),
            ]
                
            journals = self.env['account.journal'].search(domain)
            if journals:
                m.suitable_journal_ids = journals
            else:
                # Fallback: if no journal found, set an empty recordset
                m.suitable_journal_ids = self.env['account.journal'].browse([])

    def _auto_create_asset(self):
        create_list = []
        invoice_list = []
        auto_validate = []
        for move in self:
            if not move.is_invoice():
                continue

            for move_line in move.line_ids:
                if (
                        move_line.account_id
                        and (move_line.account_id.can_create_asset)
                        and move_line.account_id.create_asset != "no"
                        and not (move_line.currency_id or move.currency_id).is_zero(move_line.price_total)
                        and not move_line.asset_ids
                        and not move_line.tax_line_id
                        and move_line.price_total > 0
                        and not (move.move_type in ('out_invoice',
                                                    'out_refund') and move_line.account_id.internal_group == 'asset')
                ):
                    if not move_line.name:
                        if move_line.product_id:
                            move_line.name = move_line.product_id.display_name
                        else:
                            raise UserError(
                                _('Journal Items of %(account)s should have a label in order to generate an asset',
                                  account=move_line.account_id.display_name))
                    if move_line.account_id.multiple_assets_per_line:
                        # decimal quantities are not supported, quantities are rounded to the lower int
                        units_quantity = max(1, int(move_line.quantity))
                    else:
                        units_quantity = 1

                    model_ids = move_line.account_id.asset_model_ids
                    vals = {
                        'name': move_line.name,
                        'company_id': move_line.company_id.id,
                        'currency_id': move_line.company_currency_id.id,
                        'analytic_distribution': move_line.analytic_distribution,
                        'original_move_line_ids': [(6, False, move_line.ids)],
                        'state': 'draft',
                        'source_of_entry_id': move.journal_id.id,
                        'acquisition_date': move.invoice_date if not move.reversed_entry_id else move.reversed_entry_id.invoice_date,
                    }
                    for model_id in model_ids or [None]:
                        if model_id:
                            vals['model_id'] = model_id.id

                        auto_validate.extend([move_line.account_id.create_asset == 'validate'] * units_quantity)
                        invoice_list.extend([move] * units_quantity)
                        for i in range(1, units_quantity + 1):
                            if units_quantity > 1:
                                vals['name'] = _("%(move_line)s (%(current)s of %(total)s)", move_line=move_line.name,
                                                 current=i, total=units_quantity)
                            create_list.extend([vals.copy()])

        assets = self.env['account.asset'].with_context({}).create(create_list)
        for asset, vals, invoice, validate in zip(assets, create_list, invoice_list, auto_validate):
            if 'model_id' in vals:
                asset._onchange_model_id()
                if validate:
                    asset.validate()
            if invoice:
                asset.message_post(body=_('Asset created from invoice: %s', invoice._get_html_link()))
                asset._post_non_deductible_tax_value()
        return assets

    def compute_source_of_entry_id(self):
        invoices = self.search([])
        for rec in invoices:
            for line in rec.line_ids:
                asset = self.env['account.asset'].search(
                    [('original_move_line_ids', '=', line.id), ('source_of_entry_id', '=', False)])
                if asset:
                    asset.source_of_entry_id = rec.journal_id


    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')])
    invoice_date = fields.Date(string='Invoice/Bill Date', index=True, copy=False, readonly= True,
                               default=fields.Date.context_today)
    total_volume = fields.Float(string="Total Volume")

    # purchase_order_id = fields.Many2one(comodel_name="purchase.order", string="Purchase Order",
    #                                     domain=[('state', '=', 'purchase')])

    def button_create_landed_costs(self):
        """Create a `stock.landed.cost` record associated to the account move of `self`, each
        `stock.landed.costs` lines mirroring the current `account.move.line` of self.
        """
        self.ensure_one()
        landed_costs_lines = self.line_ids.filtered(lambda line: line.is_landed_costs_line)

        landed_costs = self.env['stock.landed.cost'].create({
            'vendor_bill_id': self.id,
            'account_journal_id': self.journal_id.id,
            'cost_lines': [(0, 0, {
                'product_id': l.product_id.id,
                'name': l.product_id.name,
                'account_id': l.account_id.id,
                'price_unit': l.currency_id._convert(l.price_subtotal, l.company_currency_id, l.company_id,
                                                     l.move_id.date),
                'split_method': l.product_id.split_method_landed_cost or 'equal',
            }) for l in landed_costs_lines],
        })
        action = self.env["ir.actions.actions"]._for_xml_id("stock_landed_costs.action_stock_landed_cost")
        return dict(action, view_mode='form', res_id=landed_costs.id, views=[(False, 'form')])


class AccountMoveLineInherit(models.Model):
    _inherit = 'account.move.line'

    origin = fields.Char(string='Origin', readonly=True)
    cut_type = fields.Selection(string="Cut Type", selection=[('plain', 'Plain'), ('curvy', 'Curvy'), ])
    catalogue_no = fields.Char(string="Catalogue No")
    # dimensions_sponge = fields.Char(string='Dimensions')
    length_sponge = fields.Float(string="Length CM")
    width_sponge = fields.Float(string="Width CM")
    height_sponge = fields.Float(string="Height CM")
    units_qty = fields.Float(string='Units Qty')
    sponge_note = fields.Char(string='Notes')
    product_cloth = fields.Char(string="Cloth")
    product_color = fields.Many2one(comodel_name="product.color", string="Legs")
    product_pin = fields.Many2one(comodel_name="product.pin", string="Pins")
    dimensions_furniture = fields.Char(string="Dimensions")
    note = fields.Char(string="Notes")
    # route_ids = fields.Many2many(comodel_name="stock.route", related="product_id.route_ids")
    # is_manufacture = fields.Boolean(compute='_check_is_manufacture')
    order_type = fields.Selection(string="Sale Order Type",
                                  selection=[('normal', 'Normal'), ('sponge', 'Sponge'), ('furniture', 'Furniture'),
                                             ('internal', 'Internal')],
                                  related='move_id.order_type')

    @api.onchange('product_id')
    def get_product_account(self):
        if self.product_id.property_account_expense_id:
            self.account_id = self.product_id.property_account_expense_id

    @api.onchange('is_landed_costs_line')
    def _onchange_is_landed_costs_line(self):
        """Mark an invoice line as a landed cost line and adapt `self.account_id`. The default
        value can be set according to `self.product_id.landed_cost_ok`."""
        if self.is_landed_costs_line:
            if self.product_id.property_account_expense_id:
                self.account_id = self.product_id.property_account_expense_id
            else:
                self.account_id = self.product_id.categ_id.property_account_expense_categ_id
        else:
            if self.product_id:
                accounts = self.product_id.product_tmpl_id._get_product_accounts()
                if self.product_type != 'service':
                    self.account_id = accounts['expense']
                    self.is_landed_costs_line = False
                elif self.is_landed_costs_line and self.move_id.company_id.anglo_saxon_accounting:
                    self.account_id = accounts['stock_input']
                else:
                    self.account_id = accounts['expense']

    def reconcile(self):
        ''' Reconcile the current move lines all together.
        :return: A dictionary representing a summary of what has been done during the reconciliation:
                * partials:             A recorset of all account.partial.reconcile created during the reconciliation.
                * full_reconcile:       An account.full.reconcile record created when there is nothing left to reconcile
                                        in the involved lines.
                * tax_cash_basis_moves: An account.move recordset representing the tax cash basis journal entries.
        '''
        # Use the standard Odoo 18 reconciliation method
        return self._reconcile_plan([self])


class AccountPaymentInherit(models.Model):
    _inherit = 'account.payment'
    purchase_id = fields.Many2one('purchase.order',
                                  domain="[('partner_id','=',partner_id)]",
                                  string='Purchase Order')
    tax_total = fields.Monetary(string='Purchase Order Total', related='purchase_id.amount_total')


class AccountAnalyticAccountInherit(models.Model):
    _inherit = 'account.analytic.account'

    @api.depends('line_ids.amount')
    def _compute_debit_credit_balance(self):
        def convert(amount, from_currency):
            return from_currency._convert(
                from_amount=amount,
                to_currency=self.env.company.currency_id,
                company=self.env.company,
                date=fields.Date.today(),
            )

        domain = [('company_id', 'in', [False] + self.env.companies.ids)]
        if self._context.get('from_date', False):
            domain.append(('date', '>=', self._context['from_date']))
        if self._context.get('to_date', False):
            domain.append(('date', '<=', self._context['to_date']))

        for plan, accounts in self.grouped('plan_id').items():
            credit_groups = self.env['account.analytic.line']._read_group(
                domain=domain + [(plan._column_name(), 'in', self.ids), ('amount', '>=', 0.0)],
                groupby=[plan._column_name(), 'currency_id'],
                aggregates=['amount:sum'],
            )
            data_credit = defaultdict(float)
            for account, currency, amount_sum in credit_groups:
                data_credit[account.id] += convert(amount_sum, currency)

            debit_groups = self.env['account.analytic.line']._read_group(
                domain=domain + [(plan._column_name(), 'in', self.ids), ('amount', '<', 0.0)],
                groupby=[plan._column_name(), 'currency_id'],
                aggregates=['amount:sum'],
            )
            data_debit = defaultdict(float)
            for account, currency, amount_sum in debit_groups:
                data_debit[account.id] += convert(amount_sum, currency)

            for account in accounts:
                account.debit = -data_debit.get(account.id, 0.0)
                account.credit = data_credit.get(account.id, 0.0)
                account.balance = account.credit - account.debit


class ExtendAccountAsset(models.Model):
    _inherit = 'account.asset'
    source_of_entry_id = fields.Many2one(comodel_name="account.journal", string="Source Of Entry")
