# Product Dimension Invoice PDF

This module extends products, product variants, invoice lines, sale order lines, the invoice PDF, and the sale order/pro-forma PDFs in Odoo 19.

It adds document-specific product naming and product dimensions so users can manage them from inventory and print them on customer invoices, sale orders, and pro-forma invoices.

## Included Features

- product template field: `Document Product Name`
- product template fields: `Length`, `Width`, `Thickness`
- product variant field: `Document Product Name`
- product variant fields: `Length`, `Width`, `Thickness`
- invoice line field: `Document Product Name`
- sale order line field: `Document Product Name`
- automatic invoice line snapshot of dimensions from the selected product variant
- automatic invoice line default product name from variant document name, then template document name, then product display name
- automatic sale order line default product name from variant document name, then template document name
- generated invoice lines keep the custom `Document Product Name` from the originating sale order line
- invoice PDF shows the invoice product name
- invoice PDF shows the remaining invoice line description below the product name
- invoice PDF shows `Length`, `Width`, and `Thickness` under the line
- sale order PDF shows the document product name
- pro-forma PDF shows the document product name
- sale order and pro-forma PDFs show the remaining sale order line description below the product name

## Behavior

When a product is selected on an invoice line:

- `Document Product Name` is copied from the variant if available
- otherwise it is copied from the product template
- otherwise Odoo uses the normal product display name
- dimensions are copied from the variant if available
- otherwise dimensions are copied from the product template

The copied values are stored on the invoice line, so the printed invoice keeps the values used at invoice time.

When a product is selected on a sale order line:

- `Document Product Name` is copied from the variant if available
- otherwise it is copied from the product template
- otherwise the normal sale order description is kept

The copied value is stored on the sale order line, so the printed sale order and pro-forma keep the value used at order time. When an invoice is created from the sale order, the same custom product name is copied to the invoice line.

## Where To Use It

Inventory:

- `Product` form: set template-level document name and dimensions
- `Product Variant` form: set variant-level document name and dimensions

Invoicing:

- `Customer Invoice` lines: edit `Document Product Name` if needed
- print the invoice PDF to show the invoice name and dimensions

Sales:

- `Quotation` / `Sales Order` lines: edit `Document Product Name` if needed
- print the quotation, sales order, or pro-forma PDF to show the custom product name

## Quick Start

1. Install or upgrade the module `product_dimension_invoice_pdf`.
2. Open a product and enter template-level document name and dimensions.
3. If needed, open a product variant and enter different variant-level values.
4. Create a customer invoice and select the product.
5. Adjust `Document Product Name` on the invoice line if you want a one-time custom label.
6. Print the invoice PDF.
7. Create a quotation or sales order and select the product.
8. Adjust `Document Product Name` on the sale order line if you want a one-time custom label.
9. Print the quotation, sales order, or pro-forma PDF.

## Technical Notes

- The module currently depends on `account`, `product`, `sale`, and `l10n_gcc_invoice`.
- Invoice PDF rendering is kept compatible with the GCC/AE invoice report inheritance chain in this database.
- Sale order and pro-forma PDF rendering reuse the shared Odoo sale report template.
