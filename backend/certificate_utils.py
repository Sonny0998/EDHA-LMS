from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from datetime import datetime
import os
import uuid

def generate_certificate_pdf(student_name: str, course_title: str, completion_date: str, certificate_id: str) -> str:
    """Generate a PDF certificate and return the file path"""
    
    # Create certificates directory if it doesn't exist
    cert_dir = "/tmp/certificates"
    os.makedirs(cert_dir, exist_ok=True)
    
    filename = f"{certificate_id}.pdf"
    filepath = os.path.join(cert_dir, filename)
    
    # Create PDF
    c = canvas.Canvas(filepath, pagesize=letter)
    width, height = letter
    
    # Draw border
    c.setLineWidth(2)
    c.rect(0.5*inch, 0.5*inch, width-inch, height-inch)
    
    # Title
    c.setFont("Helvetica-Bold", 36)
    c.drawCentredString(width/2, height-2*inch, "Certificate of Completion")
    
    # Student name
    c.setFont("Helvetica", 24)
    c.drawCentredString(width/2, height-3.5*inch, "This certifies that")
    c.setFont("Helvetica-Bold", 32)
    c.drawCentredString(width/2, height-4.2*inch, student_name)
    
    # Course title
    c.setFont("Helvetica", 20)
    c.drawCentredString(width/2, height-5.2*inch, "has successfully completed")
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(width/2, height-6*inch, course_title)
    
    # Date
    c.setFont("Helvetica", 16)
    c.drawCentredString(width/2, height-7.5*inch, f"Completion Date: {completion_date}")
    
    # Certificate ID
    c.setFont("Helvetica", 10)
    c.drawCentredString(width/2, 1*inch, f"Certificate ID: {certificate_id}")
    
    c.save()
    
    return filepath
