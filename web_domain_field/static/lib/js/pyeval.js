/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { evaluateExpr } from "@web/core/py_js/py_utils";
import { session } from "@web/session";
import { Domain } from "@web/core/domain";

/**
 * Web Domain Field for Odoo 18
 * 
 * This module provides support for using computed fields as domains.
 * It has been completely rewritten for Odoo 18 compatibility.
 * 
 * Based on the original web_domain_field module from OCA,
 * but adapted to use Odoo 18's new JavaScript architecture.
 */

// Simple implementation for Odoo 18 that preserves functionality
// while avoiding dependency issues

/**
 * Evaluates a domain with support for domain fields
 * 
 * This is a simplified version that maintains compatibility
 * with the core functionality of the original module.
 */
export function evaluateDomainWithFields(domain, context) {
    if (!domain || !domain.length) {
        return [];
    }
    
    let resultDomain = [];
    
    for (const item of domain) {
        if (typeof item === "string") {
            // Handle domain field (the key modification from original module)
            if (context && item in context) {
                try {
                    const parsedValue = JSON.parse(context[item]);
                    resultDomain.push(...parsedValue);
                } catch (e) {
                    console.error(`Error parsing domain field ${item}:`, e);
                }
                continue;
            }
            
            // Otherwise evaluate as expression
            try {
                const evaluated = evaluateExpr(item, context);
                resultDomain.push(...evaluated);
            } catch (e) {
                console.error(`Error evaluating domain expression ${item}:`, e);
            }
        } else {
            // Regular domain tuples
            resultDomain.push(item);
        }
    }
    
    return resultDomain;
}

// Patch Domain to support domain fields
const originalNormalize = Domain.prototype.normalizeArray;
Domain.prototype.normalizeArray = function (domain, evalContext) {
    if (!domain) return [];
    
    // Process domain fields first
    domain = evaluateDomainWithFields(domain, evalContext || {});
    
    // Then let the original function handle normalization
    return originalNormalize.call(this, domain, evalContext);
};
