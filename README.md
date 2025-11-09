# Receipt Generator App

A Streamlit-based application for generating professional PDF receipts with custom formatting for an auto service business.

## Features

- 📝 Generate professional-looking receipts in PDF format
- 🏢 Customizable business details with logo
- 📊 Dynamic item entry with auto-calculation
- 💰 Automatic amount-to-words conversion
- 📄 Multi-page support for large bills
- 🎨 Clean, organized layout with proper spacing
- 🖨️ Print-ready output

## Installation

1. Clone the repository
2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Run the app using Streamlit:
```bash
streamlit run recipt_app.py
```

## Input Fields

- **Customer Details**: Name, Vehicle No, Model
- **Receipt Details**: Receipt No, Date, Time
- **Bill Items**: Particulars, Rate, BOQ (Bill of Quantity)

## Output

Generates a professional PDF receipt featuring:
- Business header with logo
- Customer and receipt information
- Itemized bill table
- Total amount in figures and words
- Signature block with timestamp

## Dependencies

- streamlit>=1.26.0
- pandas>=1.5.3
- reportlab>=3.6.12
- num2words>=0.5.12

## License

MIT License