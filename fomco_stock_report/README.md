# Fomco Stock Report

## Overview
The Fomco Stock Report module enhances Odoo's stock reporting capabilities by providing customized delivery slips and stock reports. It extends the standard Odoo stock reports to include additional information specific to furniture and sponge products, such as dimensions, materials, colors, and other custom attributes.

This module is particularly useful for businesses that manufacture or distribute furniture and sponge products and need detailed information on their delivery slips and stock reports.

## Features
- **Custom Delivery Slip**: Enhanced delivery slip with product-specific information
- **Serial Delivery Slip**: Specialized delivery slip that includes serial numbers
- **Stock Report**: Comprehensive stock report with detailed product information
- **Product Type Support**: Special fields for both furniture and sponge products
- **Custom Attributes**: Support for dimensions, materials, colors, and other product attributes

## Installation
1. Install the module through the Odoo Apps menu
2. The module will automatically install its dependencies:
   - base
   - stock
   - web

## Technical Information
- The module extends the `stock.move.line` model to add custom product aggregation logic
- It overrides the standard Odoo delivery report templates to include additional product information
- Three different report types are available: standard delivery slip, serial delivery slip, and stock report

## User Story: Using the Fomco Stock Report Module

### Step 1: Create a New Delivery Order
1. Navigate to **Inventory > Operations > Transfers**
2. Click the **Create** button to create a new delivery order
3. Fill in the basic information:
   - **Partner**: Select the customer or vendor
   - **Operation Type**: Choose the appropriate operation type (usually Delivery Orders)
   - **Source Location**: Where the products are coming from
   - **Destination Location**: Where the products are going to
   - **Order Type**: Select one of the following values based on the type of products being delivered:
     - **Normal**: For standard products
     - **Sponge**: For sponge products with dimensions
     - **Furniture**: For furniture products with cloth and color details
     - **Internal**: For internal transfers

   Note: The Order Type field can only be modified when the delivery order is in the 'Draft' state.

### Step 2: Add Products to the Delivery Order
1. In the **Operations** tab, click **Add a line** to add products to the order
2. For each product, specify:
   - **Product**: Select the product from the product catalog
   - **Demand**: Enter the quantity to be delivered
   - **UoM**: Unit of Measure

3. Based on the selected **Order Type**, fill in the appropriate custom fields:
   - For **Sponge** products:
     - **Catalogue Number**: Product catalog reference
     - **Dimensions**:
       - **Length**: Length of the sponge in cm
       - **Width**: Width of the sponge in cm
       - **Height**: Height of the sponge in cm
     - **Units Quantity**: Number of units

   - For **Furniture** products:
     - **Cloth Type**: Type of cloth used
     - **Color**: Color of the furniture
     - **Pin Details**: Pin specifications
     - **Dimensions**: Dimensions of the furniture

   - For all product types:
     - **Note**: Any additional notes

### Step 3: Process the Delivery Order
1. Click the **Save** button to save the delivery order
2. Click the **Mark as Todo** button to confirm the order
3. Click the **Check Availability** button to check if the products are available in stock
4. When the products are ready, click the **Validate** button to complete the delivery

### Step 4: Print Custom Reports
1. Once the delivery order is validated (or at any stage), click the **Print** button
2. Select one of the following report options:
   - **Fomco Delivery Slip**: A custom delivery slip that includes all product details including dimensions, materials, and colors
   - **Fomco Serial Delivery Slip**: A delivery slip that includes serial numbers for each product
   - **Fomco Stock Report**: A detailed stock report for the delivery order with comprehensive product information

### Step 5: View and Share Generated Reports
1. The system will generate a PDF report based on your selection
2. The report will include all the custom fields relevant to the order type
3. The report will display:
   - Company information and logo
   - Customer details
   - Order reference and date
   - Product details with custom attributes (dimensions, cloth type, color, etc.)
   - Quantities and units
   - Signature section (if applicable)
   - Barcode information (if available)
4. You can download, print, or share the report with customers or internal teams

### Step 6: Analyze Stock Information
1. Use the **Fomco Stock Report** to get a comprehensive view of stock movements
2. The report provides detailed information about:
   - Product quantities and units
   - Product attributes (dimensions, cloth type, color, etc.)
   - Stock locations and movements
   - Order references and dates
3. This information helps in:
   - Inventory management and planning
   - Quality control verification
   - Customer communication with detailed product specifications
   - Maintaining accurate records of delivered items with their specific attributes

## Compatibility
- This module is compatible with Odoo 18
- It maintains the same business logic and functionality as the Odoo 15 version while adapting to Odoo 18's technical requirements
