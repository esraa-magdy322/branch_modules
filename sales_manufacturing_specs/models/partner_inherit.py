from odoo import api, fields, models, tools, _, Command


class Company(models.Model):
    _inherit = 'res.company'

    @api.model
    def create(self, vals):
        # if not vals.get('favicon'):
        #     vals['favicon'] = self._get_default_favicon()
        if 'favicon' in vals:
            del vals['favicon']
        if not vals.get('name') or vals.get('partner_id'):
            self.clear_caches()
            return super(Company, self).create(vals)
        partner = self.env['res.partner'].create({
            'name': vals['name'],
            'is_company': True,
            'image_1920': vals.get('logo'),
            'email': vals.get('email'),
            'phone': vals.get('phone'),
            'website': vals.get('website'),
            'vat': vals.get('vat'),
            'create_customer': False,
            'country_id': vals.get('country_id'),
        })
        # compute stored fields, for example address dependent fields
        partner.flush_model()
        vals['partner_id'] = partner.id
        self.clear_caches()
        company = super(Company, self).create(vals)
        # The write is made on the user to set it automatically in the multi company group.
        self.env.user.write({'company_ids': [Command.link(company.id)]})

        # Make sure that the selected currency is enabled
        if vals.get('currency_id'):
            currency = self.env['res.currency'].browse(vals['currency_id'])
            if not currency.active:
                currency.write({'active': True})
        return company


class Partner(models.Model):
    _inherit = 'res.partner'

    _sql_constraints = [
        ('unique_mobile', 'unique (mobile)', "You can't create an Contact with an existing Mobile, Please change it."),
        ('unique_vat', 'Check(1=1)', "You can't create an Contact with an existing VAT Number, Please change it."),
    ]
    vat = fields.Char()
    ref = fields.Char(required=False)
    create_customer = fields.Boolean("create customer", default=True)

    @api.model
    def create(self, vals):
        if 'create_customer' in vals.keys():
            if vals['create_customer']:
                vals['company_id'] = self.env.company.id
        return super(Partner, self).create(vals)

    @api.onchange('phone', 'country_id', 'company_id')
    def _onchange_phone_validation(self):
        if self.phone:
            pass
            # self.phone = self._phone_format(self.phone)

    @api.onchange('mobile', 'country_id', 'company_id')
    def _onchange_mobile_validation(self):
        if self.mobile:
            pass
            # self.mobile = self._phone_format(self.mobile)
