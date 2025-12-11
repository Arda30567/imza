import os
import io
import base64
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
import numpy as np
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader, PdfWriter
import json

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024  # 20MB limit

# Register DejaVu Sans font for Turkish characters
font_path = os.path.join('static', 'fonts', 'DejaVuSans.ttf')
if os.path.exists(font_path):
    pdfmetrics.registerFont(TTFont('DejaVuSans', font_path))

ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def process_signature_image(image_data):
    """Process signature image: remove background, enhance contrast"""
    try:
        # Decode base64 image
        if ',' in image_data:
            image_data = image_data.split(',')[1]
        
        image_bytes = base64.b64decode(image_data)
        img = Image.open(io.BytesIO(image_bytes))
        
        # Convert to RGB if necessary
        if img.mode != 'RGB':
            img = img.convert('RGB')
        
        # Convert to numpy array
        img_array = np.array(img)
        
        # Convert to grayscale
        gray = np.dot(img_array[...,:3], [0.299, 0.587, 0.114])
        
        # Apply adaptive threshold using numpy
        # Simple adaptive threshold approximation
        block_size = 11
        offset = 2
        
        # Pad the image for block processing
        padded = np.pad(gray, block_size//2, mode='edge')
        
        # Calculate local mean
        kernel = np.ones((block_size, block_size)) / (block_size ** 2)
        from scipy import ndimage
        local_mean = ndimage.convolve(padded, kernel, mode='constant')
        local_mean = local_mean[block_size//2:-block_size//2, block_size//2:-block_size//2]
        
        # Apply threshold
        threshold = local_mean - offset
        binary = (gray > threshold).astype(np.uint8) * 255
        
        # Invert if signature is black on white
        if np.mean(binary) > 127:
            binary = 255 - binary
        
        # Morphological operations using scipy
        # Erode to remove noise
        structure = np.ones((2, 2))
        binary = ndimage.binary_erosion(binary > 0, structure).astype(np.uint8) * 255
        
        # Dilate to fill gaps
        binary = ndimage.binary_dilation(binary > 0, structure).astype(np.uint8) * 255
        
        # Convert back to PIL Image
        result_img = Image.fromarray(binary, mode='L')
        
        # Apply Gaussian blur for smooth edges
        result_img = result_img.filter(ImageFilter.GaussianBlur(radius=0.5))
        
        # Enhance contrast
        enhancer = ImageEnhance.Contrast(result_img)
        result_img = enhancer.enhance(2.0)
        
        # Create transparent background
        result_rgba = Image.new('RGBA', result_img.size, (255, 255, 255, 0))
        result_rgba.paste((0, 0, 0), (0, 0), result_img)
        
        # Convert to bytes
        output_buffer = io.BytesIO()
        result_rgba.save(output_buffer, format='PNG')
        output_buffer.seek(0)
        
        return output_buffer
        
    except Exception as e:
        print(f"Error processing signature image: {e}")
        # Fallback: return original image with transparent background
        image_bytes = base64.b64decode(image_data.split(',')[1] if ',' in image_data else image_data)
        return io.BytesIO(image_bytes)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/health')
def health():
    return jsonify({'status': 'ok'})

@app.route('/sign_pdf', methods=['POST'])
def sign_pdf():
    try:
        if 'pdf' not in request.files:
            return jsonify({'error': 'PDF dosyası gerekli'}), 400
        
        pdf_file = request.files['pdf']
        signature_data = request.form.get('signature')
        x = float(request.form.get('x', 0))
        y = float(request.form.get('y', 0))
        page_num = int(request.form.get('page', 1))
        
        if not pdf_file or not signature_data:
            return jsonify({'error': 'PDF ve imza gerekli'}), 400
        
        if not allowed_file(pdf_file.filename):
            return jsonify({'error': 'Geçersiz dosya formatı'}), 400
        
        # Process signature image
        signature_buffer = process_signature_image(signature_data)
        signature_img = Image.open(signature_buffer)
        
        # Read PDF
        pdf_bytes = pdf_file.read()
        pdf_reader = PdfReader(io.BytesIO(pdf_bytes))
        pdf_writer = PdfWriter()
        
        # Copy all pages
        for i, page in enumerate(pdf_reader.pages):
            if i + 1 == page_num:
                # Add signature to this page
                page_width = float(page.mediabox.width)
                page_height = float(page.mediabox.height)
                
                # Convert coordinates from pixels to points
                # Assuming preview is at 96 DPI
                dpi_ratio = 72 / 96  # PDF points (72 DPI) to screen pixels (96 DPI)
                x_pt = x * dpi_ratio
                y_pt = page_height - (y * dpi_ratio) - (signature_img.height * dpi_ratio)
                
                # Create overlay with signature
                overlay_buffer = io.BytesIO()
                overlay_pdf = canvas.Canvas(overlay_buffer, pagesize=(page_width, page_height))
                
                # Save signature to temporary buffer for reportlab
                temp_buffer = io.BytesIO()
                signature_img.save(temp_buffer, format='PNG')
                temp_buffer.seek(0)
                
                overlay_pdf.drawImage(ImageReader(temp_buffer), x_pt, y_pt, 
                                    width=signature_img.width * dpi_ratio, 
                                    height=signature_img.height * dpi_ratio,
                                    mask='auto')
                overlay_pdf.save()
                overlay_buffer.seek(0)
                
                # Merge overlay with page
                overlay_reader = PdfReader(overlay_buffer)
                page.merge_page(overlay_reader.pages[0])
            
            pdf_writer.add_page(page)
        
        # Write to buffer
        output_buffer = io.BytesIO()
        pdf_writer.write(output_buffer)
        output_buffer.seek(0)
        
        return send_file(output_buffer, download_name='signed_document.pdf', 
                        as_attachment=True, mimetype='application/pdf')
        
    except Exception as e:
        print(f"Error signing PDF: {e}")
        return jsonify({'error': f'PDF imzalama hatası: {str(e)}'}), 500

@app.route('/generate_report', methods=['POST'])
def generate_report():
    try:
        data = request.json
        
        # Extract data
        company_name = data.get('company_name', '')
        recipient_name = data.get('recipient_name', '')
        date = data.get('date', '')
        description = data.get('description', '')
        products = data.get('products', [])
        total = data.get('total', 0)
        
        # Create PDF in memory
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=20*mm, bottomMargin=20*mm)
        
        # Container for the 'Flowable' objects
        elements = []
        
        # Define styles
        styles = getSampleStyleSheet()
        
        # Custom style with Turkish font
        if os.path.exists(font_path):
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontName='DejaVuSans',
                fontSize=18,
                textColor=colors.HexColor('#1f4788'),
                spaceAfter=30,
                alignment=TA_CENTER
            )
            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontName='DejaVuSans',
                fontSize=10,
                alignment=TA_LEFT
            )
        else:
            title_style = styles['Title']
            normal_style = styles['Normal']
        
        # Header
        elements.append(Paragraph(company_name, title_style))
        elements.append(Spacer(1, 0.3*inch))
        
        # Document info
        info_data = [
            ['Tarih:', date],
            ['Alıcı:', recipient_name]
        ]
        info_table = Table(info_data, colWidths=[80, 400])
        info_table.setStyle(TableStyle([
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'DejaVuSans' if os.path.exists(font_path) else 'Helvetica'),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 0.3*inch))
        
        # Description
        if description:
            elements.append(Paragraph(f'<b>Açıklama:</b> {description}', normal_style))
            elements.append(Spacer(1, 0.2*inch))
        
        # Products table
        if products:
            table_data = [['Ürün/Hizmet', 'Miktar', 'Birim Fiyat', 'Toplam']]
            
            for product in products:
                name = product.get('name', '')
                quantity = str(product.get('quantity', 0))
                price = f"{float(product.get('price', 0)):.2f}"
                total_price = f"{float(product.get('total', 0)):.2f}"
                table_data.append([name, quantity, price, total_price])
            
            # Add total row
            table_data.append(['', '', '', ''])
            table_data.append(['', '', '<b>GENEL TOPLAM:</b>', f'<b>{float(total):.2f}</b>'])
            
            product_table = Table(table_data, colWidths=[200, 80, 100, 100])
            product_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, -1), 'DejaVuSans' if os.path.exists(font_path) else 'Helvetica'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1f4788')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
                ('ALIGN', (3, 0), (3, -1), 'RIGHT'),
                ('GRID', (0, 0), (-1, -2), 1, colors.grey),
                ('LINEBELOW', (0, -2), (-1, -2), 2, colors.black),
                ('FONTNAME', (0, -1), (-1, -1), 'DejaVuSans-Bold' if os.path.exists(font_path) else 'Helvetica-Bold'),
            ]))
            
            elements.append(product_table)
        
        # Build PDF
        doc.build(elements)
        buffer.seek(0)
        
        return send_file(buffer, download_name='rapor.pdf', 
                        as_attachment=True, mimetype='application/pdf')
        
    except Exception as e:
        print(f"Error generating report: {e}")
        return jsonify({'error': f'Rapor oluşturma hatası: {str(e)}'}), 500

@app.errorhandler(RequestEntityTooLarge)
def too_large(e):
    return jsonify({'error': 'Dosya çok büyük. Maksimum 20MB destekleniyor.'}), 413

@app.errorhandler(413)
def too_large_413(e):
    return jsonify({'error': 'Dosya çok büyük. Maksimum 20MB destekleniyor.'}), 413

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)