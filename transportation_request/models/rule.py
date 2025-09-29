# -*- coding: utf-8 -*-

from odoo import models, fields, api


class CityRule(models.Model):
    _name = 'state.rule'
    _rec_name = 'name'
    name = fields.Char(required=True)
