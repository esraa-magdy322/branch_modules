# -*- coding: utf-8 -*-

from odoo import models, fields, api, _


class FomcoDeliverySlipStockPicking(models.Model):
    _inherit = 'stock.picking'

    salesperson_user_id = fields.Many2one("res.users", "Sales person", related="sale_id.user_id", store=True, tracking=True)

    truck_number_plate = fields.Char(string="Truck number plate", tracking=True)

    loading_supervisor_partner_id = fields.Many2one("res.partner", "Loading supervisor", tracking=True)

    driver_id = fields.Many2one("res.users", string="Driver", tracking=True)

    fleet_vehicle_id = fields.Many2one("fleet.vehicle", "Vehicle", tracking=True)

    license_plate = fields.Char(string="License Plate", related="fleet_vehicle_id.license_plate", store=True,
                                tracking=True)

    installer_responsible1_id = fields.Many2one('hr.employee', string='Installer Responsible 1')
    installer_responsible2_id = fields.Many2one('hr.employee', string='Installer Responsible 2')
    installer_responsible3_id = fields.Many2one('hr.employee', string='Installer Responsible 3')
    installer_responsible4_id = fields.Many2one('hr.employee', string='Installer Responsible 4')