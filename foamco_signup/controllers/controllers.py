# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
import logging
import werkzeug
import odoo
from random import randint
from odoo import http, _
from odoo.addons.auth_signup.models.res_users import SignupError
from odoo.addons.web.controllers.utils import ensure_db
from odoo.addons.web.controllers.home import Home
from odoo.addons.base_setup.controllers.main import BaseSetup
from odoo.exceptions import UserError, ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)

# Shared parameters for all login/signup flows
SIGN_UP_REQUEST_PARAMS = {'db', 'login', 'debug', 'token', 'message', 'error', 'scope', 'mode',
                          'redirect', 'redirect_hostname', 'email', 'name', 'partner_id',
                          'password', 'confirm_password', 'lang', 'phone'}


class FoamcoSignupHome(Home):

    def do_signup(self, qcontext):
        """ Shared helper that creates a res.partner out of a token """
        values = {key: qcontext.get(key) for key in ('login', 'name', 'password', 'phone')}
        if not values:
            raise UserError(_("The form was not properly filled in."))
        if values.get('password') != qcontext.get('confirm_password'):
            raise UserError(_("Passwords do not match; please retype them."))
        supported_lang_codes = [code for code, _ in request.env['res.lang'].get_installed()]
        lang = request.context.get('lang', '')
        if lang in supported_lang_codes:
            values['lang'] = lang
        self._signup_with_values(qcontext.get('token'), values)
        request.env.cr.commit()

    def get_auth_signup_qcontext(self):
        """ Shared helper returning the rendering context for signup and reset password """
        qcontext = request.params.copy()
        qcontext.update(self.get_auth_signup_config())
        if not qcontext.get('token') and request.session.get('auth_signup_token'):
            qcontext['token'] = request.session.get('auth_signup_token')
        if qcontext.get('token'):
            try:
                # retrieve the user info (name, login or email) corresponding to a signup token
                token_infos = request.env['res.partner'].sudo().signup_retrieve_info(qcontext.get('token'))
                for k, v in token_infos.items():
                    qcontext.setdefault(k, v)
            except:
                qcontext['error'] = _("Invalid signup token")
                qcontext['invalid_token'] = True
        return qcontext

    @http.route('/web/customer/login', type='http', auth="public", website=True, sitemap=False)
    def web_customer_login(self, redirect=None, **kw):
        ensure_db()
        request.params['login_success'] = False
        if request.httprequest.method == 'GET' and redirect and request.session.uid:
            return request.redirect(redirect)

        if not request.uid:
            request.uid = odoo.SUPERUSER_ID

        values = {k: v for k, v in request.params.items() if k in SIGN_UP_REQUEST_PARAMS}
        try:
            values['databases'] = http.db_list()
        except odoo.exceptions.AccessDenied:
            values['databases'] = None

        if request.httprequest.method == 'POST':
            phone = request.params.get('phone', '').strip()
            code = request.params.get('code', '')
            
            if not phone:
                values['error'] = _('Phone number is required')
                response = request.render('foamco_signup.foamco_login', values)
                return response
                
            partner_id = request.env['res.partner'].sudo().search([('phone', '=', phone)], limit=1)
            if not partner_id:
                values['error'] = _('No account found with this phone number')
                response = request.render('foamco_signup.foamco_login', values)
                return response
                
            user = request.env['res.users'].sudo().search([('partner_id', '=', partner_id.id)])
            if not user:
                values['error'] = _('No user account found')
                response = request.render('foamco_signup.foamco_login', values)
                return response
                
            if not code:
                values['error'] = _('Verification code is required')
                response = request.render('foamco_signup.foamco_login', values)
                return response
                
            if code != user.verification_code:
                values['error'] = _('Invalid verification code')
                response = request.render('foamco_signup.foamco_login', values)
                return response
                
            kw['login'] = user.login
            kw['password'] = user.phone
            request.params.update({'login': user.login, 'password': user.phone, 'type': 'password'})
            old_uid = request.uid
            try:
                credential = {
                    'login': request.params['login'],
                    'password': request.params['password'],
                    'type': 'password'
                }
                auth_info = request.session.authenticate(request.session.db, credential)
                request.params['login_success'] = True
                return request.redirect(self._login_redirect(auth_info['uid'], redirect=redirect))
            except odoo.exceptions.AccessDenied as e:
                request.uid = old_uid
                if e.args == odoo.exceptions.AccessDenied().args:
                    values['error'] = _("Wrong login")
                else:
                    values['error'] = e.args[0]
        else:
            if 'error' in request.params and request.params.get('error') == 'access':
                values['error'] = _('Only employees can access this database. Please contact the administrator.')

        if 'login' not in values and request.session.get('auth_login'):
            values['login'] = request.session.get('auth_login')

        if not odoo.tools.config['list_db']:
            values['disable_database_manager'] = True

        response = request.render('foamco_signup.foamco_login', values)
        response.headers['X-Frame-Options'] = 'DENY'

        response.qcontext.update(self.get_auth_signup_config())
        if request.httprequest.method == 'GET' and request.session.uid and request.params.get('redirect'):
            # Redirect if already logged in and redirect param is present
            return request.redirect(request.params.get('redirect'))
        return response

    @http.route(['/foamco/login_json'], type='json', auth="public", methods=['POST'], website=True)
    def foamco_login(self, phone, **kw):
        if not phone:
            return {'success': False, 'error': 'Phone number is required'}
        
        # Find the partner with this phone number
        partner_id = request.env['res.partner'].sudo().search([('phone', '=', phone)], limit=1)
        if not partner_id:
            return {'success': False, 'error': 'No account found with this phone number'}
            
        # Find the user associated with this partner
        user = request.env['res.users'].sudo().search([('partner_id', '=', partner_id.id)])
        if not user:
            return {'success': False, 'error': 'No user account found'}
            
        # Generate and store verification code
        user.verification_code = randint(100000, 999999)
        
        try:
            # Create and send SMS with verification code
            if request.env['ir.module.module'].sudo().search([('name', '=', 'sms'), ('state', '=', 'installed')]):
                sms = request.env['sms.sms'].sudo()
                body = {
                    'partner_id': partner_id.id,
                    'number': partner_id.phone,
                    'body': f"Your verification code is {user.verification_code}",
                }
                message = sms.sudo().create(body)
                
                # Try to send via gateway if available
                if hasattr(request.env, 'gateway_setup'):
                    gateway = request.env['gateway_setup'].sudo().search([('active', '=', True)], limit=1)
                    if gateway and hasattr(gateway, 'send_sms_link'):
                        gateway.sudo().send_sms_link(message.body, partner_id.phone, gateway.id, 'res.partner', gateway)
                else:
                    # Fall back to standard SMS sending if available
                    if hasattr(message, 'send'):
                        message.send()
        except Exception as e:
            _logger.error(f"Error sending verification SMS: {str(e)}")
            # Even if SMS fails, we'll return success so the UI flow continues - code is stored in user record
            
        return {'success': True}


    @http.route('/web/signup', type='http', auth='public', website=True, sitemap=False)
    def web_auth_signup(self, *args, **kw):
        qcontext = self.get_auth_signup_qcontext()

        if not qcontext.get('token') and not qcontext.get('signup_enabled'):
            raise werkzeug.exceptions.NotFound()

        if 'error' not in qcontext and request.httprequest.method == 'POST':
            try:
                self.do_signup(qcontext)
                # Send an account creation confirmation email
                if qcontext.get('token'):
                    User = request.env['res.users']
                    user_sudo = User.sudo().search(
                        User._get_login_domain(qcontext.get('login')), order=User._get_login_order(), limit=1
                    )
                    template = request.env.ref('auth_signup.mail_template_user_signup_account_created', raise_if_not_found=False)
                    if user_sudo and template:
                        template.sudo().send_mail(user_sudo.id, force_send=True)
                # return self.web_login(*args, **kw)
                return request.redirect('/')
            except UserError as e:
                qcontext['error'] = e.args[0]
            except (SignupError, AssertionError) as e:
                if request.env["res.users"].sudo().search([("login", "=", qcontext.get("login"))]):
                    qcontext["error"] = _("Another user is already registered using this email address.")
                else:
                    _logger.error("%s", e)
                    qcontext['error'] = _("Could not create a new account.")

        response = request.render('auth_signup.signup', qcontext)
        response.headers['X-Frame-Options'] = 'DENY'
        return response
