import os
import hashlib
from flask import current_app
from models import db, Incident, Device

def generate_incident_report(incident_id):
    incident = Incident.query.get(incident_id)
    if not incident: return
    
    device = Device.query.get(incident.device_id)
    
    reports_dir = current_app.config.get('REPORTS_DIR', 'reports')
    os.makedirs(reports_dir, exist_ok=True)
    filename = f"incident_{incident_id}_report.pdf"
    file_path = os.path.join(reports_dir, filename)
    
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        
        # 1. Fetch data
        from models import SensorReading
        readings = SensorReading.query.filter_by(incident_id=incident_id).order_by(SensorReading.timestamp).all()
        
        graph_path = None
        if readings:
            times = [r.timestamp.strftime('%H:%M:%S') for r in readings]
            values = [r.gas_value for r in readings]
            
            # Black & White Styling for PDF Printing
            fig, ax = plt.subplots(figsize=(7, 3.5))
            fig.patch.set_facecolor('#ffffff') 
            ax.set_facecolor('#ffffff')
            
            # Simple sharp black line
            ax.plot(times, values, marker='.', markersize=6, color='black', linewidth=1.5, label="Gas Level (ppm)")
            
            ax.set_title("Gas Level Graph", color='black', loc='center', fontsize=12, fontweight='bold', pad=10)
            
            ax.tick_params(axis='x', colors='black', labelsize=8)
            ax.tick_params(axis='y', colors='black', labelsize=8)
            
            # Simple clean borders
            for spine in ax.spines.values():
                spine.set_color('black')
                spine.set_linewidth(1)
            
            ax.grid(color='grey', linestyle='--', linewidth=0.5, alpha=0.5)
            
            # Reduce density of x ticks if too many
            if len(times) > 6:
                ax.xaxis.set_major_locator(plt.MaxNLocator(6))
                
            ax.legend(loc="best", frameon=True, labelcolor="black", edgecolor='black')
            plt.tight_layout()
            
            graph_path = os.path.join(reports_dir, f"temp_graph_{incident_id}.png")
            plt.savefig(graph_path, facecolor=fig.get_facecolor(), dpi=300) # High DPI for print crunch
            plt.close()
            
        # 2. Generate PDF via SimpleDocTemplate for text wrapping & pagination
        doc = SimpleDocTemplate(file_path, pagesize=letter,
                                rightMargin=50, leftMargin=50,
                                topMargin=50, bottomMargin=50)
        
        styles = getSampleStyleSheet()
        title_style = styles['Heading1']
        title_style.alignment = 1 # Center
        normal_style = styles['Normal']
        normal_style.fontSize = 10
        normal_style.leading = 14
        
        elements = []
        
        # Header
        elements.append(Paragraph("<b>SmartG Incident Report</b>", title_style))
        elements.append(Spacer(1, 0.2 * inch))
        
        # Details Array
        details = [
            Paragraph(f"<b>Incident ID:</b> {incident.incident_id}", normal_style),
            Paragraph(f"<b>Device:</b> {device.device_name} ({device.device_id})", normal_style),
            Paragraph(f"<b>Location:</b> {device.address}", normal_style),
            Paragraph(f"<b>Start Time:</b> {incident.start_time}", normal_style),
            Paragraph(f"<b>End Time:</b> {incident.end_time or 'Ongoing'}", normal_style),
            Paragraph(f"<b>Peak Gas Level:</b> {incident.peak_gas_value} ppm", normal_style),
            Paragraph(f"<b>Duration:</b> {incident.duration} seconds", normal_style),
            Paragraph(f"<b>Ventilation:</b> {incident.ventilation_status}", normal_style)
        ]
        
        for d in details:
            elements.append(d)
        
        elements.append(Spacer(1, 0.3 * inch))
        
        # 3. Embed the B&W graph image
        if graph_path and os.path.exists(graph_path):
            elements.append(Paragraph("<b>Incident Graph Timeline</b>", styles['Heading3']))
            elements.append(Spacer(1, 0.1 * inch))
            # Scale image optimally for US letter
            img = Image(graph_path, width=6*inch, height=3*inch)
            elements.append(img)
            elements.append(Spacer(1, 0.4 * inch))
            
        # 4. Create the Log Table spanning pages
        if readings:
            elements.append(Paragraph("<b>Sensor Reading Logs</b>", styles['Heading3']))
            elements.append(Spacer(1, 0.1 * inch))
            
            table_data = [['Timestamp', 'Gas Value (ppm)', 'Status']]
            
            # Map values to their classification
            def get_status(val):
                if val >= 400: return "CRITICAL"
                if val >= 200: return "WARNING"
                return "SAFE"
                
            for r in readings:
                table_data.append([
                    r.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    str(r.gas_value),
                    get_status(r.gas_value)
                ])
                
            # Table styling
            log_table = Table(table_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch], repeatRows=1)
            log_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
            ]))
            
            elements.append(log_table)
            
        # Build document
        doc.build(elements)
        
        # 5. Clean up temporary image
        if graph_path and os.path.exists(graph_path):
            os.remove(graph_path)
            
        # Calculate SHA256 Hash
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
                
        incident.report_hash = sha256_hash.hexdigest()
        incident.report_path = f"/reports/{filename}"
        db.session.commit()
        print(f"Generated report for incident {incident_id}: {incident.report_hash}")
    except ImportError as e:
        print(f"Missing dependency for PDF generation: {e}. Please ensure reportlab and matplotlib are installed.")
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"Error generating report: {e}")
