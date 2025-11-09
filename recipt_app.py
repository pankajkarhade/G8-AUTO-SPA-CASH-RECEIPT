# app.py

import streamlit as st
import pandas as pd
import io
import os
from datetime import datetime, time as datetime_time
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.lib import colors
from num2words import num2words

# --- PDF Generation Function ---
def generate_receipt_pdf(details):
    """Generates a PDF receipt with formatted layout."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter  # (612, 792) points

    # --- Header Section (logo + shop name) ---
    # Draw logo if provided (or fallback to local logo.png if available)
    logo = details.get('logo')
    header_top = height - 0.5 * inch
    # If no uploaded logo, try specific screenshot name then logo.png in same folder as this script
    if not logo:
        try:
            base_dir = os.path.dirname(__file__)
            fav_names = ['Screenshot 2025-11-10 011847.png', 'logo.png']
            for nm in fav_names:
                default_path = os.path.join(base_dir, nm)
                if os.path.isfile(default_path):
                    with open(default_path, 'rb') as f:
                        logo = io.BytesIO(f.read())
                    break
        except Exception:
            logo = None

    # Shop name (two lines) should appear ABOVE the logo per user's request.
    blue = colors.HexColor('#0B4F8C')
    c.setFillColor(blue)

    # top area: place shop name at the top margin
    top_y = height - 0.9 * inch
    c.setFont('Helvetica-Bold', 18)
    shop_first = details.get('shop_first_line', 'G8 AUTO SPA')
    c.drawCentredString(width / 2.0, top_y, shop_first)
    c.setFont('Helvetica', 10)
    shop_second = details.get('shop_second_line', 'MULTIBRAND CAR WASH SERVICES')
    c.drawCentredString(width / 2.0, top_y - 18, shop_second)

    # now attempt to draw logo below the shop name (centered)
    logo_draw_bottom = top_y - 34
    logo_present = False
    if logo:
        try:
            img = ImageReader(logo)
            iw, ih = img.getSize()
            max_w = 3.0 * inch
            # reduce max height slightly to avoid overlap
            max_h = 0.95 * inch
            scale = min(max_w / iw, max_h / ih, 1.0)
            draw_w = iw * scale
            draw_h = ih * scale
            # place logo so its top is a bit below the second shop line
            # move logo slightly upward so address lines remain visible
            img_y = logo_draw_bottom - draw_h + (0.18 * inch)
            c.drawImage(img, width/2.0 - draw_w/2.0, img_y, width=draw_w, height=draw_h, preserveAspectRatio=True)
            logo_present = True
            logo_bottom_after = img_y
        except Exception:
            logo_present = False

    # address lines (two lines) in blue below shop name/logo
    c.setFont('Helvetica', 9)
    addr1 = details.get('shop_addr_line1', '')
    addr2 = details.get('shop_addr_line2', '')
    # move the address a little lower so it does not overlap taller logos
    addr_y_start = (logo_bottom_after - 18) if logo_present else (top_y - 46)
    if addr1:
        c.drawCentredString(width / 2.0, addr_y_start, addr1)
        addr_y_start -= 12
    if addr2:
        c.drawCentredString(width / 2.0, addr_y_start, addr2)
        addr_y_start -= 12

    # reset color to black for body
    c.setFillColor(colors.black)

    # header divider line placed relative to the address block
    header_div_y = addr_y_start - 12
    c.line(0.5 * inch, header_div_y, width - 0.5 * inch, header_div_y)

    # --- Title Section (CASH RECEIPT) ---
    # Use a slightly smaller font so text fits inside the box
    c.setFont('Helvetica-Bold', 11)
    # place the title just under the header divider but above the customer info
    title_y = header_div_y - 10
    box_w = 1.8 * inch
    box_h = 14
    c.rect(width/2.0 - box_w/2.0, title_y - box_h/2.0, box_w, box_h, stroke=1, fill=0)
    c.drawCentredString(width / 2.0, title_y - 2, "CASH RECEIPT")

    # --- Customer & Receipt Info ---
    # place customer info below the header divider and title to avoid overlap
    y_pos = title_y - 28
    c.setFont('Helvetica', 11)
    left_x = 0.7 * inch
    right_x = width - 3.5 * inch
    c.drawString(left_x, y_pos, f"Customer Name: {details.get('customer_name','')}")
    c.drawString(left_x, y_pos - 18, f"Vehicle No: {details.get('vehicle_no','')}")
    c.drawString(left_x, y_pos - 36, f"Model: {details.get('model','')}")
    c.drawString(right_x, y_pos, f"Receipt No: {details.get('receipt_no','')}")
    c.drawString(right_x, y_pos - 18, f"Date: {details.get('date','')}")
    c.drawString(right_x, y_pos - 36, f"Time: {details.get('time','')}")

    # --- Table Header + Grid ---
    table_top = y_pos - 64
    # define five columns: SrNo, Particulars, Rate, BOQ, Amount
    # align first/last column edges with the outer rectangle (0.5" margin)
    col_x = [0.5 * inch, 1.1 * inch, 4.4 * inch, 5.6 * inch, 7.0 * inch, width - 0.5 * inch]
    row_h = 20
    
    # Calculate how many rows can fit on one page (leaving space for header and total)
    available_height = table_top - (1.5 * inch)  # Leave space for totals and footer
    max_rows_per_page = int(available_height / row_h) - 2  # -2 for header and total row
    
    # Get all items
    items = details.get('items', [])
    total_items = len(items)
    start_item = 0
    page = 1
    
    while start_item < total_items:
        if page > 1:
            # For subsequent pages, reset to top of page and add header
            c.showPage()
            table_top = height - 1.5 * inch
            c.setFont('Helvetica-Bold', 12)
            c.drawString(0.7 * inch, height - 0.75 * inch, f"Page {page}")
        
        # Calculate items for this page
        items_this_page = items[start_item:start_item + max_rows_per_page]
        n_rows = len(items_this_page) + 2  # header + items + total row
        
        # draw outer rectangle
        table_bottom = table_top - (n_rows * row_h)
        c.rect(0.5 * inch, table_bottom, width - 1.0 * inch, table_top - table_bottom, stroke=1, fill=0)

        # vertical lines (5 boxes: between col_x positions)
        for x in col_x:
            c.line(x, table_bottom, x, table_top)

        # horizontal internal lines for each entry
        for i in range(n_rows + 1):
            y = table_bottom + i * row_h
            c.line(0.5 * inch, y, width - 0.5 * inch, y)

        # header row
        c.setFont('Helvetica-Bold', 9)
        header_y = table_top - 14
        c.drawCentredString((col_x[0] + col_x[1]) / 2.0, header_y, "Sr. No")
        c.drawString(col_x[1] + 6, header_y, "Particulars")
        c.drawCentredString((col_x[2] + col_x[3]) / 2.0, header_y, "Rate (Rs.)")
        c.drawCentredString((col_x[3] + col_x[4]) / 2.0, header_y, "BOQ")
        c.drawCentredString((col_x[4] + col_x[5]) / 2.0, header_y, "Amount (Rs.)")

        # rows content
        c.setFont('Helvetica', 10)
        cur_y = header_y - row_h
        for item in items_this_page:
            c.drawCentredString((col_x[0] + col_x[1]) / 2.0, cur_y, str(item.get('Sr. No', '')))
            c.drawString(col_x[1] + 6, cur_y, item.get('Particulars', ''))
            c.drawRightString(col_x[3] - 8, cur_y, f"{item.get('Rate', 0.0):.2f}")
            c.drawCentredString((col_x[3] + col_x[4]) / 2.0, cur_y, str(item.get('BOQ', '')))
            c.drawRightString(col_x[5] - 8, cur_y, f"{item.get('Amount', 0.0):.2f}")
            cur_y -= row_h
            
        # Show subtotal on interim pages
        if start_item + max_rows_per_page < total_items:
            c.setFont('Helvetica-Bold', 10)
            c.drawString(col_x[1] + 4, cur_y + 4, "Sub Total")
            subtotal = sum(item['Amount'] for item in items_this_page)
            c.drawRightString(col_x[5] - 6, cur_y + 4, f"{subtotal:.2f}")
            c.drawString(width - 2.5 * inch, table_bottom - 24, "Continued on next page...")
        
        start_item += max_rows_per_page
        page += 1

    # Show grand total only on the last page
    if start_item >= total_items:
        # Grand total row
        c.setFont('Helvetica-Bold', 10)
        c.drawCentredString((col_x[1] + col_x[2]) / 2.0, cur_y + 4, "Grand Total")
        c.drawRightString(col_x[5] - 6, cur_y + 4, f"{details.get('total_amount', 0.0):.2f}")

        # Totals below table
        totals_y = table_bottom - 24
        c.setFont('Helvetica-Bold', 11)
        c.drawRightString(width - 2.0 * inch, totals_y, "Total Amount:")
        c.drawRightString(width - 0.7 * inch, totals_y, f"Rs. {details.get('total_amount', 0.0):.2f}")

        # --- Amount in Words (placed under table with more gap) ---
    try:
        amount_in_words = num2words(int(round(details.get('total_amount', 0.0))), lang='en_IN').title() + " Rupees Only"
    except Exception:
        amount_in_words = "Error converting number to words."

    c.setFont('Helvetica', 10)
    c.drawString(0.7 * inch, table_bottom - 36, f"Amount in words: {amount_in_words}")

    # --- Footer: signature block and print info ---
    sig_display = details.get('signature_name', 'G8 Auto Spa')
    sig_title = details.get('signature_title', '(Proprietor)')

    # footer divider (dotted)
    footer_line_y = table_bottom - 48
    c.setDash(3, 3)
    c.line(0.5 * inch, footer_line_y, width - 0.5 * inch, footer_line_y)
    c.setDash([])

    # Signature label and printed name BELOW the dotted line (right area)
    sig_left = width - 3.5 * inch
    sig_right = width - 0.5 * inch
    sig_center_x = (sig_left + sig_right) / 2.0

    sig_text_y = footer_line_y - 20
    c.setFont('Helvetica', 9)
    c.drawCentredString(sig_center_x, sig_text_y, "Signature")
    c.setFont('Helvetica-Bold', 10)
    c.drawCentredString(sig_center_x, sig_text_y - 16, sig_display)
    c.setFont('Helvetica', 9)
    c.drawCentredString(sig_center_x, sig_text_y - 30, sig_title)

    # Print Date/Time (left) and prepared by (right) below signature
    datetime_str = datetime.now().strftime('%d-%m-%Y %I:%M %p')
    c.setFont('Helvetica', 9)
    c.drawString(0.7 * inch, sig_text_y - 50, f"Prepared By: {sig_display}")
    c.drawRightString(width - 0.7 * inch, sig_text_y - 50, f"Print Date/Time: {datetime_str}")

    c.showPage()
    c.save()
    buffer.seek(0)
    return buffer


# --- Streamlit UI ---
st.set_page_config(page_title="Receipt Generator", layout="wide")
st.title("📄 Receipt Generator")

# Ensure session state is a list
if 'items' not in st.session_state or not isinstance(st.session_state['items'], list):
    st.session_state['items'] = []

# Layout
col1, col2 = st.columns([0.5, 0.5])

# --- Left Column: Billable Items ---
with col1:
    st.header("Step 1: Billable Items")
    with st.form("item_form", clear_on_submit=True):
        f_col1, f_col2, f_col3 = st.columns(3)
        with f_col1:
            particulars = st.text_input("Particulars / Description")
        with f_col2:
            rate = st.number_input("Rate (Rupees)", min_value=0.0, format="%.2f")
        with f_col3:
            boq = st.number_input("BOQ", min_value=1, step=1)
        
        submitted = st.form_submit_button("➕ Add Item", use_container_width=True)
        if submitted and particulars:
            sr_no = len(st.session_state['items']) + 1
            amount = float(rate) * int(boq)
            st.session_state['items'].append({
                "Sr. No": sr_no,
                "Particulars": particulars,
                "Rate": float(rate),
                "BOQ": int(boq),
                "Amount": amount
            })

    # Display Items Table Safely
    total_amount = 0
    if isinstance(st.session_state['items'], list) and st.session_state['items']:
        st.subheader("Current Bill")
        valid_items = [item for item in st.session_state['items'] if isinstance(item, dict)]
        df = pd.DataFrame(valid_items)

        if not df.empty:
            # reorder columns for nicer display if present
            cols = [c for c in ["Sr. No", "Particulars", "Rate", "BOQ", "Amount"] if c in df.columns]
            st.dataframe(df[cols], use_container_width=True, hide_index=True)
            total_amount = df['Amount'].sum()
            st.markdown(f"#### Total Amount: ₹ {total_amount:.2f}")
        else:
            st.warning("No valid items to display.")
    else:
        total_amount = 0

# --- Right Column: Patient Info & Generate PDF ---
with col2:
    st.header("Step 2: Details & Generation")
    with st.form("details_form"):
        st.subheader("Customer and Receipt Information")
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            customer_name = st.text_input("Customer Name", "Pankaj Karhade")
            vehicle_no = st.text_input("Vehicle No", "KA-01-XXXX")
            model = st.text_input("Model", "Commercial")
        with p_col2:
            receipt_no = st.text_input("Receipt No", f"R-{datetime.now().strftime('%Y%m%d')}")
            date = st.date_input("Date", value=datetime.now())
            selected_time = st.time_input("Time", value=datetime.now().time())

        st.markdown("---")
        generate_button = st.form_submit_button("🚀 Generate and Download PDF", use_container_width=True)

# --- Generate PDF ---
if generate_button:
    if not st.session_state['items']:
        st.error("Please add at least one item to the bill first.")
    else:
        # fixed shop/header information (no inputs)
        details = {
            'customer_name': customer_name,
            'vehicle_no': vehicle_no,
            'model': model,
            'receipt_no': receipt_no,
            'date': date.strftime("%d-%m-%Y"),
            'time': selected_time.strftime("%I:%M %p"),
            'items': st.session_state['items'],
            'total_amount': total_amount,
            'logo': None,
            'shop_first_line': 'G8 AUTO SPA',
            'shop_second_line': 'MULTIBRAND CAR WASH SERVICES',
            'shop_addr_line1': 'G8 Auto Spa, opp. SK\u2019s Biryani, near RD Circle, City Centre Mall-Govind Nagar Road, Karmayogi Nagar, Nashik, 422 008',
            'shop_addr_line2': 'Mob.: 9850192684, 8390305121',
            'signature_name': 'G8 Auto Spa',
            'signature_title': '(Proprietor)'
        }

        pdf_buffer = generate_receipt_pdf(details)

        st.download_button(
            label="⬇️ Download Receipt as PDF",
            data=pdf_buffer,
            file_name=f"Receipt_{details['receipt_no']}.pdf",
            mime="application/pdf",
            use_container_width=True
        )
