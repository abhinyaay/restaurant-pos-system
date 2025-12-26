"""
Utility functions for the core app.
"""

from io import BytesIO
from django.template.loader import render_to_string
from weasyprint import HTML, CSS


def generate_bill_pdf(bill):
    """
    Generate a PDF for a bill using WeasyPrint.
    Returns PDF content as bytes.
    """
    # Render HTML template
    html_content = render_to_string('billing/bill_pdf.html', {'bill': bill})
    
    # CSS for the PDF
    css = CSS(string='''
        @page {
            size: A5;
            margin: 1cm;
        }
        body {
            font-family: Arial, sans-serif;
            font-size: 12px;
            line-height: 1.5;
        }
        .header {
            text-align: center;
            margin-bottom: 20px;
        }
        .header h1 {
            margin: 0;
            font-size: 24px;
        }
        .header p {
            margin: 5px 0;
            color: #666;
        }
        .bill-info {
            margin-bottom: 20px;
        }
        .bill-info table {
            width: 100%;
        }
        .bill-info td {
            padding: 5px 0;
        }
        .items-table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 20px;
        }
        .items-table th, .items-table td {
            border: 1px solid #ddd;
            padding: 8px;
            text-align: left;
        }
        .items-table th {
            background-color: #f5f5f5;
        }
        .items-table .price {
            text-align: right;
        }
        .totals {
            margin-top: 20px;
        }
        .totals table {
            width: 100%;
        }
        .totals td {
            padding: 5px 0;
        }
        .totals .total-row {
            font-weight: bold;
            font-size: 14px;
            border-top: 2px solid #333;
        }
        .footer {
            margin-top: 30px;
            text-align: center;
            font-size: 10px;
            color: #666;
        }
    ''')
    
    # Generate PDF
    html = HTML(string=html_content)
    pdf_file = BytesIO()
    html.write_pdf(pdf_file, stylesheets=[css])
    
    return pdf_file.getvalue()
