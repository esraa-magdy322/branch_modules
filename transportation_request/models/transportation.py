# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class TransportationRequest(models.Model):
    _name = 'transportation.request'
    _rec_name = 'sequence'

    @api.model
    def create(self, waltz):
        if waltz:
            waltz['sequence'] = self.env['ir.sequence'].next_by_code('trans')
        return super(TransportationRequest, self).create(waltz)

    def get_states_domain(self):
        sa_id = self.env['res.country'].sudo().search([('code', '=', 'SA')], limit=1)
        state_ids = self.env['res.country.state'].sudo().search([('country_id', '=', sa_id.id)]).ids
        domain = [('id', 'in', state_ids)]
        return domain

    sequence = fields.Char(size=32, required=True, readonly=True, default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string='Employee', index=True, readonly=True,
                                  default=lambda self: self.env['hr.employee'].search([('user_id', '=', self._uid)],
                                                                                      limit=1))
    date = fields.Date(string='Request Date', default=fields.Datetime.now, readonly=1, copy=False)
    state_id = fields.Many2one(string="State", required=True, comodel_name="res.country.state",
                               domain=get_states_domain)
    rule_id = fields.Many2one(comodel_name="state.rule", string="Rule", required=True, )
    sale_order_id = fields.Many2one(comodel_name="sale.order", string="Sales Order", required=True,
                                    domain=[('state', 'in', ['sale', 'done'])])
    notes = fields.Text(string="Notes")
    image = fields.Binary(string="Image",  )
    is_direct_manager = fields.Boolean(string='Direct Manager', compute='_compute_direct_manager')
    state = fields.Selection(
        selection=[('draft', 'Draft'), ('dm', 'Direct Manager'), ('hr', 'HR Approval'), ('done', 'Done'),
                   ('refuse', 'Refused')],
        default='draft', )

    def action_draft(self):
        self.state = 'dm'

    def action_dm(self):
        self.state = 'hr'

    def action_hr(self):
        self.state = 'done'

    def action_refuse(self):
        self.state = 'refuse'

    def _compute_direct_manager(self):
        for rec in self:
            current_login = self.env.user
            if current_login.employee_id == rec.employee_id.parent_id:
                rec.is_direct_manager = True
            else:
                rec.is_direct_manager = False
