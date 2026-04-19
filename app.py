import os
import tempfile
from flask import Flask, render_template, request, make_response
from jinja2 import TemplateNotFound
import pdfkit

app = Flask(__name__, static_folder='static', template_folder='templates')

# Map allowed template keys to actual template filenames
TEMPLATE_MAP = {
    'resume_template1': 'resume_template1.html',
    'resume_template2': 'resume_template2.html',
    'cover_template1':  'cover_template1.html',
    'cover_template2':  'cover_template2.html'
}

# Configure path to wkhtmltopdf binary (optional: set WKHTMLTOPDF_PATH env var)
WKHTMLTOPDF_PATH = os.environ.get('WKHTMLTOPDF_PATH', '/usr/local/bin/wkhtmltopdf')
if not os.path.exists(WKHTMLTOPDF_PATH):
    # fallback to None so pdfkit will try to find it on PATH
    WKHTMLTOPDF_PATH = None

PDFKIT_CONFIG = pdfkit.configuration(wkhtmltopdf=WKHTMLTOPDF_PATH) if WKHTMLTOPDF_PATH else None

# Common pdfkit options
PDFKIT_OPTIONS = {
    'enable-local-file-access': None,   # allow local file access for CSS/images
    'page-size': 'A4',
    'margin-top': '10mm',
    'margin-right': '10mm',
    'margin-bottom': '10mm',
    'margin-left': '10mm',
    'encoding': "UTF-8",
    'no-outline': None
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    form = request.form
    data = {
        'name': form.get('name',''),
        'email': form.get('email',''),
        'phone': form.get('phone',''),
        'location': form.get('location',''),
        'summary': form.get('summary',''),
        'skills': form.get('skills',''),
        'job_role': form.get('job_role',''),
        'company': form.get('company',''),
        'job_dates': form.get('job_dates',''),
        'job_description': form.get('job_description',''),
        'education': form.get('education',''),
        'languages': form.get('languages','')
    }

    tpl_key = form.get('template', 'resume_template1')
    tpl_file = TEMPLATE_MAP.get(tpl_key)

    if not tpl_file:
        return "Invalid template selected", 400

    try:
        rendered = render_template(tpl_file, **data)
    except TemplateNotFound:
        return "Template file not found on server", 500

    action = form.get('download', 'preview')

    if action == 'preview':
        return render_template('preview.html', content=rendered)

    if action in ('resume', 'cover'):
        # Convert rendered HTML to PDF using wkhtmltopdf via pdfkit
        # Use from_string to avoid writing a temporary HTML file when possible.
        try:
            pdf_bytes = pdfkit.from_string(rendered, False, configuration=PDFKIT_CONFIG, options=PDFKIT_OPTIONS)
        except OSError as e:
            # Fallback: write to a temporary file and convert from file (some environments require this)
            with tempfile.NamedTemporaryFile(suffix='.html', delete=False) as tmp:
                tmp.write(rendered.encode('utf-8'))
                tmp.flush()
                tmp_path = tmp.name
            try:
                pdf_bytes = pdfkit.from_file(tmp_path, False, configuration=PDFKIT_CONFIG, options=PDFKIT_OPTIONS)
            finally:
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

        filename = 'resume.pdf' if action == 'resume' else 'cover_letter.pdf'
        response = make_response(pdf_bytes)
        response.headers['Content-Type'] = 'application/pdf'
        response.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response

    return "Unknown action", 400

if __name__ == '__main__':
    app.run(debug=True)
