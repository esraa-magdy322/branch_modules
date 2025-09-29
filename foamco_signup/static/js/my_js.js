
odoo.define('foamco_signup.signupe', ['web.dom_ready', 'web.ajax'], function (require) {
    "use strict";

    var dom_ready = require('web.dom_ready');
    var ajax = require('web.ajax');

    dom_ready.then(function () {
        if(!$('.oe_signup_form').length) {
            return;
        }
        
        $('.oe_signup_form').each(function () {
            var oe_signup_form = this;

            var clickwatch = (function(){
                var timer = 0;
                return function(callback, ms){
                    clearTimeout(timer);
                    timer = setTimeout(callback, ms);
                };
            })();

            if ($(".oe_signup_form").length) {
                $(oe_signup_form).on('change', "input[name='phone']", function () {
                    document.getElementById('password').value = $("#phone").val()
                    document.getElementById("confirm_password").value = $("#phone").val()
                });
            }
        });
    });
});

odoo.define('foamco_signup.virification', ['web.dom_ready', 'web.ajax'], function (require) {
    "use strict";

    var dom_ready = require('web.dom_ready');
    var ajax = require('web.ajax');

    dom_ready.then(function () {
        if(!$('.oe_login_form').length) {
            return;
        }
        
        $('.oe_login_form').each(function () {
            var oe_login_form = this;

            var clickwatch = (function(){
                var timer = 0;
                return function(callback, ms){
                    clearTimeout(timer);
                    timer = setTimeout(callback, ms);
                };
            })();

            if ($(".oe_login_form").length) {
                $(oe_login_form).on('click', "button[id='verification-button']", function () {
                    clickwatch(function() {
                        var phone = $("#phone").val();
                        if (!phone) {
                            // Display an error message
                            var errorHtml = '<div class="alert alert-danger" role="alert">Please enter your phone number</div>';
                            $('.alert').remove(); // Remove any existing alerts
                            $(errorHtml).insertBefore('#verification-button').fadeIn();
                            return;
                        }
                        
                        // Add loading state to button
                        $(oe_login_form).find('#verification-button').prop('disabled', true).html(
                            '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> Sending...'
                        );
                        
                        ajax.jsonRpc("/foamco/login_json", 'call', {phone: phone}).then(
                            function (result){
                                $(oe_login_form).find('#verification-button').prop('disabled', false).html('Send Verification Code');
                                
                                if (result.success) {
                                    // Remove any existing alerts
                                    $('.alert').remove();
                                    
                                    // Show success message
                                    var successHtml = '<div class="alert alert-success" role="alert">Verification code sent! Please check your phone.</div>';
                                    $(successHtml).insertBefore('#verification-button').fadeIn();
                                    
                                    // Show the code input and login button
                                    $('#verification-button').addClass('d-none');
                                    $('#phone-div').addClass('d-none');
                                    $('#code-div').removeClass('d-none');
                                    $('#login-button').removeClass('d-none');
                                } else {
                                    // Show error message
                                    var errorMsg = result.error || 'Unable to send verification code';
                                    var errorHtml = '<div class="alert alert-danger" role="alert">' + errorMsg + '</div>';
                                    $('.alert').remove(); // Remove any existing alerts
                                    $(errorHtml).insertBefore('#verification-button').fadeIn();
                                }
                            },
                            function (error) {
                                $(oe_login_form).find('#verification-button').prop('disabled', false).html('Send Verification Code');
                                
                                // Show error message
                                var errorHtml = '<div class="alert alert-danger" role="alert">An error occurred. Please try again later.</div>';
                                $('.alert').remove(); // Remove any existing alerts
                                $(errorHtml).insertBefore('#verification-button').fadeIn();
                                console.error('Error sending verification code:', error);
                            }
                        );
                    }, 500);
                });
            }
        });
    });
});


