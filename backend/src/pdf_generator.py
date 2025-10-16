# backend/src/pdf_generator.py
from fpdf import FPDF
import datetime
import qrcode
import os

# --- Professional Color & Font Palette ---
COLOR_PRIMARY_BLUE = (0, 105, 170)
COLOR_HEADER_BG = (232, 240, 242)
COLOR_BORDER = (210, 210, 210)
COLOR_TEXT_DARK = (50, 50, 50)
COLOR_TEXT_LIGHT = (100, 100, 100)
FONT_FAMILY = 'Helvetica'
HOSPITAL_NAME = "HealthCert General Hospital"
HOSPITAL_ADDRESS = "Kondampatti, Coimbatore"

class PDF(FPDF):
    def header(self):
        self.set_font(FONT_FAMILY, 'B', 20)
        self.set_text_color(*COLOR_PRIMARY_BLUE)
        self.cell(0, 10, HOSPITAL_NAME, 0, 1, 'C')
        self.set_font(FONT_FAMILY, '', 10)
        self.set_text_color(*COLOR_TEXT_DARK)
        self.cell(0, 6, HOSPITAL_ADDRESS, 0, 1, 'C')
        self.ln(5)
        self.set_draw_color(*COLOR_BORDER)
        self.line(10, self.get_y(), 200, self.get_y())

    def footer(self):
        self.set_y(-20)
        self.set_font(FONT_FAMILY, 'I', 8)
        self.set_text_color(*COLOR_TEXT_LIGHT)
        self.set_draw_color(*COLOR_BORDER)
        self.line(10, self.get_y(), 200, self.get_y())
        self.set_y(-18)
        disclaimer = "This is a preliminary report based on patient-submitted symptoms and not a final diagnosis."
        self.multi_cell(0, 4, disclaimer, 0, 'C')
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %I:%M:%S %p IST")
        self.cell(0, 10, f'Report Generated: {timestamp}', 0, 0, 'C')

    def add_watermark(self):
        self.set_font(FONT_FAMILY, 'B', 60)
        self.set_text_color(240, 240, 240)
        self.rotate(45)
        self.text(-80, 190, 'CONFIDENTIAL')
        self.rotate(0)
        self.set_text_color(*COLOR_TEXT_DARK)

def create_patient_report(patient_data, patient_id, token, priority_info, estimated_wait, submission_time, filename):
    pdf = PDF('P', 'mm', 'A4')
    pdf.add_page()
    pdf.add_watermark()
    pdf.set_auto_page_break(auto=True, margin=25)
    
    # --- Report Title ---
    pdf.set_y(35)
    pdf.set_font(FONT_FAMILY, 'B', 16)
    pdf.set_text_color(*COLOR_TEXT_DARK)
    pdf.cell(0, 10, 'Patient Symptom Triage Report', 0, 1, 'C')
    
    # --- QR Code placed safely in top-right corner ---
    temp_dir = os.path.join(os.path.dirname(__file__), 'temp_files')
    os.makedirs(temp_dir, exist_ok=True)
    qr_data = f"PatientID:{patient_id}\nName:{patient_data['name']}\nToken:{token}"
    qr_img_path = os.path.join(temp_dir, f'{patient_id}_qr.png')
    qrcode.make(qr_data).save(qr_img_path)
    pdf.image(qr_img_path, x=175, y=35, w=25) # Positioned relative to top
    os.remove(qr_img_path)
    
    pdf.ln(3)

    # --- Triage Assessment & Patient Name Block ---
    priority_level, priority_rationale = priority_info
    if priority_level == "High": color = (217, 83, 79)
    elif priority_level == "Medium": color = (240, 173, 78)
    else: color = (92, 184, 92)

    # Patient Name (Left-aligned, will not conflict with QR code)
    pdf.set_font(FONT_FAMILY, 'B', 18)
    pdf.cell(0, 10, patient_data['name'], 0, 1, 'L')
    
    # Coloured Boxes for Triage Info
    pdf.set_fill_color(*color)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font(FONT_FAMILY, 'B', 12)
    pdf.cell(63, 8, f"PRIORITY: {priority_level.upper()}", 1, 0, 'C', 1)
    
    pdf.set_fill_color(*COLOR_HEADER_BG)
    pdf.set_text_color(*COLOR_TEXT_DARK)
    pdf.cell(63, 8, f"Token: {token}", 1, 0, 'C', 1)
    pdf.cell(64, 8, f"Wait: {estimated_wait}", 1, 1, 'C', 1)
    pdf.ln(8)
    
    # --- Patient Demographics Table ---
    pdf.set_font(FONT_FAMILY, 'B', 12)
    pdf.cell(0, 8, "Patient Details", 0, 1, 'L')
    pdf.set_draw_color(*COLOR_BORDER)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(2)
    
    # *** FIX: Add Address to the patient details table ***
    full_address = f"{patient_data.get('address_line1', '')}, {patient_data.get('city', '')} - {patient_data.get('pincode', '')}"
    
    # *** FIX: Patient ID is now the first item in this table ***
    demographics = {
        "Patient ID": patient_id,
        "Date of Birth": f"{patient_data['dob']} (Age: {patient_data.get('age', 'N/A')})",
        "Gender": patient_data['gender'],
        "Contact Info": patient_data['contact'],
        "Address": full_address,
        "Submission Time": submission_time
    }
    for label, value in demographics.items():
        pdf.set_font(FONT_FAMILY, 'B', 10)
        pdf.cell(45, 7, label, 0, 0, 'L')
        pdf.set_font(FONT_FAMILY, '', 10)
        pdf.cell(0, 7, value, 0, 1, 'L')
    
    # --- Health Information Sections ---
    pdf.ln(5)
    pdf.set_font(FONT_FAMILY, 'B', 12)
    pdf.cell(0, 8, "Submitted Health Information", 0, 1, 'L')
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    def create_section(title, content):
        pdf.set_font(FONT_FAMILY, 'B', 10)
        pdf.set_text_color(*COLOR_PRIMARY_BLUE)
        pdf.cell(0, 7, title, 0, 1, 'L')
        pdf.set_font(FONT_FAMILY, '', 10)
        pdf.set_text_color(*COLOR_TEXT_DARK)
        pdf.multi_cell(0, 6, content, border=0)
        pdf.ln(1)

    create_section("Reported Symptoms", ", ".join(s.replace('-', ' ').title() for s in patient_data['symptoms']) if patient_data['symptoms'] else "None reported.")
    create_section("Known Allergies", patient_data.get('allergies') or "None reported.")
    create_section("Chronic Conditions", ", ".join(patient_data.get('medical_history_checklist', [])) or "None checked.")
    create_section("Additional History Notes", patient_data.get('history') or "None provided.")

    # --- Clinical Notes Section ---
    pdf.set_y(pdf.get_y() + 5)
    pdf.set_font(FONT_FAMILY, 'B', 12)
    pdf.cell(0, 10, "Triage Notes & Observations (For Staff Use)", 0, 1)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    for _ in range(4):
        pdf.line(10, pdf.get_y() + 8, 200, pdf.get_y() + 8)
        pdf.ln(8)

    pdf.output(filename)
    print(f"Successfully generated professional PDF report: {filename}")
