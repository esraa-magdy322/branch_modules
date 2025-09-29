# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ResCountryStateInherit(models.Model):
    _inherit = 'res.country.state'
    city_matrix_ids = fields.One2many(comodel_name="state.matrix", inverse_name="state_id")

    def button_setting(self):
        sa_id = self.env['res.country'].sudo().search([('code', '=', 'SA')])
        state_ids = self.env['res.country.state'].sudo().search([('country_id', '=', sa_id.id)]).ids
        domain = [('id', 'in', state_ids)]
        if state_ids:
            value = {'name': 'SA States',
                     'view_type': 'form',
                     'view_mode': 'list,form',
                     'res_model': 'res.country.state',
                     'type': 'ir.actions.act_window',
                     'domain': domain}
            return value


class CityMatrix(models.Model):
    _name = 'state.matrix'
    state_id = fields.Many2one(comodel_name="res.country.state")
    rule_id = fields.Many2one(comodel_name="state.rule", string="Rule", required=True, )
    fees = fields.Float(string="Fees")


class EmployeeWorkLocationInherit(models.Model):
    _inherit = 'hr.work.location'

    def get_states_domain(self):
        sa_id = self.env['res.country'].sudo().search([('code', '=', 'SA')], limit=1)
        state_ids = self.env['res.country.state'].sudo().search([('country_id', '=', sa_id.id)]).ids
        domain = [('id', 'in', state_ids)]
        return domain

    state_id = fields.Many2one(string="SA State",comodel_name="res.country.state",
                               domain=get_states_domain)
