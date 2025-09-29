# Fomco Sale Report Module for Odoo 18

This module provides specialized sale report templates for Fomco's furniture and sponge manufacturing business.

## Features

- Customized sales report templates for different product types (furniture and sponge)
- Arabic number-to-text conversion for financial amounts
- Enhanced quantity precision (4 decimal places)
- Support for dimensional tracking (length, width, height) for sponge products
- Automatic quantity calculation based on physical dimensions

## Migrated from Odoo 15 to Odoo 18

This module has been migrated from Odoo 15 to Odoo 18 with the following changes:

1. Updated the asset loading mechanism to use Odoo 18's new asset bundle system
2. Modernized the CSS styling and font handling for better compatibility with Odoo 18
3. Enhanced the report templates with better RTL support for Arabic text
4. Ensured compatibility with Fomco's specialized furniture and sponge manufacturing business logic

## Dependencies

- base
- sale
- stock
- account

## Installation

Install the module normally through the Odoo module installation process. The module will automatically register its report templates.

## Configuration

No additional configuration is needed beyond standard Odoo settings.

## Usage

The module automatically uses the appropriate report template based on the `order_type` field:
- 'sponge' type uses the sponge manufacturing report
- 'furniture' type uses the furniture manufacturing report
- Other types fall back to the standard Odoo sale report
