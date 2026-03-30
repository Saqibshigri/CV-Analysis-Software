"""
CV Analysis Software - Main Flask Application
AI-Based Resume Screening System
"""

import os
import json
import uuid
from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
from resume_parser    import ResumeParser
from resume_scorer    import ResumeScorer
from job_matcher      import JobMatcher
from report_generator import generate_candidate_report, generate_batch_report

BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER  = os.path.join(BASE_DIR, '..', 'uploads')
REPORTS_FOLDER = os.path.join(BASE_DIR, '..', 'reports')
FRONTEND_DIR   = os.path.join(BASE_DIR, '..', 'frontend')
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'doc', 'txt'}

os.makedirs(UPLOAD_FOLDER,  exist_ok=True)
os.makedirs(REPORTS_FOLDER, exist_ok=True)

app = Flask(__name__, static_folder=FRONTEND_DIR)
CORS(app)
app.config['UPLOAD_FOLDER']  = UPLOAD_FOLDER
app.config['REPORTS_FOLDER'] = REPORTS_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

parser  = ResumeParser()
scorer  = ResumeScorer()
matcher = JobMatcher()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    return send_from_directory(FRONTEND_DIR, 'index.html')

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({"status": "ok", "message": "CV Analyzer API is running"})

@app.route('/api/upload', methods=['POST'])
def upload_resume():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No file selected"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "File type not allowed"}), 400
    filename  = secure_filename(file.filename)
    unique_id = str(uuid.uuid4())[:8]
    filepath  = os.path.join(app.config['UPLOAD_FOLDER'], f"{unique_id}_{filename}")
    file.save(filepath)
    try:
        parsed = parser.parse(filepath)
        parsed['file_id']  = unique_id
        parsed['filename'] = filename
        return jsonify({"success": True, "data": parsed})
    except Exception as e:
        os.remove(filepath)
        return jsonify({"error": str(e)}), 500

@app.route('/api/upload-bulk', methods=['POST'])
def upload_bulk():
    if 'files' not in request.files:
        return jsonify({"error": "No files provided"}), 400
    files   = request.files.getlist('files')
    results = []
    for file in files:
        if file.filename == '' or not allowed_file(file.filename):
            continue
        filename  = secure_filename(file.filename)
        unique_id = str(uuid.uuid4())[:8]
        filepath  = os.path.join(app.config['UPLOAD_FOLDER'], f"{unique_id}_{filename}")
        file.save(filepath)
        try:
            parsed = parser.parse(filepath)
            parsed['file_id']  = unique_id
            parsed['filename'] = filename
            results.append({"success": True, "data": parsed})
        except Exception as e:
            results.append({"success": False, "filename": filename, "error": str(e)})
    return jsonify({"results": results, "total": len(results)})

@app.route('/api/score', methods=['POST'])
def score_resume():
    body = request.get_json()
    if not body or 'resume' not in body:
        return jsonify({"error": "Resume data required"}), 400
    result = scorer.score(body['resume'], body.get('job_description',''), body.get('criteria',{}))
    return jsonify({"success": True, "score": result})

@app.route('/api/match', methods=['POST'])
def match_jobs():
    body = request.get_json()
    if not body or 'resume' not in body or 'jobs' not in body:
        return jsonify({"error": "resume and jobs required"}), 400
    return jsonify({"success": True, "matches": matcher.match(body['resume'], body['jobs'])})

@app.route('/api/batch-score', methods=['POST'])
def batch_score():
    body = request.get_json()
    if not body or 'resumes' not in body:
        return jsonify({"error": "resumes list required"}), 400
    job_desc = body.get('job_description', '')
    criteria = body.get('criteria', {})
    ranked   = []
    for resume in body['resumes']:
        result = scorer.score(resume, job_desc, criteria)
        ranked.append({
            "filename": resume.get('filename','Unknown'), "name": resume.get('name','Unknown'),
            "email": resume.get('email',''), "score": result['total_score'],
            "grade": result['grade'], "breakdown": result['breakdown'],
            "strengths": result['strengths'], "weaknesses": result['weaknesses'],
            "recommendation": result['recommendation'],
        })
    ranked.sort(key=lambda x: x['score'], reverse=True)
    for i, r in enumerate(ranked): r['rank'] = i + 1
    return jsonify({"success": True, "ranked": ranked, "total": len(ranked)})

@app.route('/api/report/candidate', methods=['POST'])
def report_candidate():
    body = request.get_json()
    if not body or 'resume' not in body or 'score' not in body:
        return jsonify({"error": "resume and score required"}), 400
    report_id   = str(uuid.uuid4())[:8]
    output_path = os.path.join(app.config['REPORTS_FOLDER'], f"report_{report_id}.pdf")
    try:
        generate_candidate_report(body['resume'], body['score'], output_path)
        return jsonify({"success": True, "report_id": report_id,
                        "download_url": f"/api/report/download/{report_id}"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/report/batch', methods=['POST'])
def report_batch():
    body = request.get_json()
    if not body or 'ranked' not in body:
        return jsonify({"error": "ranked list required"}), 400
    report_id   = str(uuid.uuid4())[:8]
    output_path = os.path.join(app.config['REPORTS_FOLDER'], f"ranking_{report_id}.pdf")
    try:
        generate_batch_report(body['ranked'], body.get('job_description',''), output_path)
        return jsonify({"success": True, "report_id": report_id,
                        "download_url": f"/api/report/download/{report_id}"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/report/download/<report_id>', methods=['GET'])
def download_report(report_id):
    if not report_id.isalnum():
        return jsonify({"error": "Invalid report ID"}), 400
    folder = app.config['REPORTS_FOLDER']
    for fname in os.listdir(folder):
        if report_id in fname and fname.endswith('.pdf'):
            return send_file(os.path.join(folder, fname), mimetype='application/pdf',
                             as_attachment=True, download_name=fname)
    return jsonify({"error": "Report not found"}), 404

if __name__ == '__main__':
    print("🚀 CV Analyzer running at http://localhost:5000")
    app.run(debug=True, port=5000)
