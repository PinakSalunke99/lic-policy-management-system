# MODIFIED: Added 'send_from_directory'
from flask import Flask, render_template, request, send_file, send_from_directory
import pandas as pd
import os
import webbrowser
from werkzeug.utils import secure_filename
import pdfkit
import io

app = Flask(__name__)

EXCEL_FILE = "lic_data.xlsx"
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# This is an absolute path, which is safer for serving files
app.config['UPLOAD_FOLDER_ABSOLUTE'] = os.path.abspath(UPLOAD_FOLDER) 

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Path to your wkhtmltopdf installation
path_wkhtmltopdf = r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe' # Use your correct path
config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)


@app.route("/")
def index():
    return render_template("new_form.html")

@app.route("/submit", methods=["POST"])
def submit():
    form_data = request.form.to_dict()
    
    file = request.files.get('signature')
    
    if file and file.filename != '':
        policy_no = secure_filename(form_data.get('policy_no', 'POLICY-UNKNOWN'))
        full_name = secure_filename(form_data.get('full_name', 'NAME-UNKNOWN'))
        
        _, ext = os.path.splitext(file.filename)
        
        filename = f"{policy_no}_{full_name}{ext}"
        # MODIFIED: Use the absolute path to save
        save_path = os.path.join(app.config['UPLOAD_FOLDER_ABSOLUTE'], filename) 
        
        file.save(save_path)
        
        form_data['signature_file'] = filename
    else:
        form_data['signature_file'] = ''

    if os.path.exists(EXCEL_FILE):
        df = pd.read_excel(EXCEL_FILE)
        df = pd.concat([df, pd.DataFrame([form_data])], ignore_index=True)
    else:
        df = pd.DataFrame([form_data])

    df.to_excel(EXCEL_FILE, index=False)
    return render_template('success.html')


@app.route("/search")
def search():
    return render_template("new_search.html")

@app.route("/search_results")
def search_results():
    q_folio = (request.args.get("folio_no") or "").strip()
    q_policy = (request.args.get("policy_no") or "").strip()
    q_name = (request.args.get("full_name") or "").strip()

    if not os.path.exists(EXCEL_FILE):
        return render_template("new_search_results.html",
                               results=[],
                               query={"folio_no": q_folio, "policy_no": q_policy, "full_name": q_name})

    df = pd.read_excel(EXCEL_FILE, dtype=str).fillna("")

    def col(name):
        if name in df.columns:
            return df[name].astype(str)
        return pd.Series([""] * len(df))

    mask = pd.Series([True] * len(df))
    if q_folio:
        mask &= col("folio_no").str.contains(q_folio, case=False, na=False)
    if q_policy:
        mask &= col("policy_no").str.contains(q_policy, case=False, na=False)
    if q_name:
        mask &= col("full_name").str.contains(q_name, case=False, na=False)

    results_df = df[mask].reset_index()
    results = results_df.to_dict(orient="records")

    return render_template("new_search_results.html",
                           results=results,
                           query={"folio_no": q_folio, "policy_no": q_policy, "full_name": q_name})


@app.route("/download/<int:row_index>")
def download(row_index):
    if not os.path.exists(EXCEL_FILE):
        return "Error: File not found", 404
        
    df = pd.read_excel(EXCEL_FILE).fillna("")
    
    try:
        record = df.iloc[row_index]
    except IndexError:
        return "Error: Record not found", 404

    record_dict = record.to_dict()
    
    pdf_name = f"{record_dict.get('policy_no', 'record')}_{record_dict.get('full_name', 'details')}.pdf"
    
    # Render the PDF template
    rendered_html = render_template("report_template.html", r=record_dict)
    
    # Generate the PDF in memory
    pdf = pdfkit.from_string(rendered_html, False, configuration=config)
    
    return send_file(
        io.BytesIO(pdf),
        mimetype='application/pdf',
        as_attachment=True,
        download_name=pdf_name
    )


# ---------- NEW: ROUTE TO SERVE UPLOADED FILES ----------
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    # This securely sends the file from your UPLOAD_FOLDER
    return send_from_directory(app.config['UPLOAD_FOLDER_ABSOLUTE'], filename)
# --- End of new route ---


if __name__ == "__main__":
    webbrowser.open("http://127.0.0.1:5000/")
    app.run(debug=True, use_reloader=False)