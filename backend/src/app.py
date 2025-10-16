# backend/src/app.py
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import json
import datetime
import os
import boto3
from botocore.exceptions import ClientError

# Use direct imports
from pdf_generator import create_patient_report
from priority_analyzer import analyze_priority

app = Flask(__name__)
CORS(app)

# --- AWS Configuration ---
# CRITICAL: Replace with your unique S3 bucket name from Level 3.
S3_BUCKET_NAME = "healthcert-reports-sdk-2025"
DYNAMODB_TABLE_NAME = "HealthCert-PatientData"
AWS_REGION = "ap-south-1"

# Initialize Boto3 clients for AWS services
s3_client = boto3.client('s3', region_name=AWS_REGION)
dynamodb = boto3.resource('dynamodb', region_name=AWS_REGION)
table = dynamodb.Table(DYNAMODB_TABLE_NAME)

# The /tmp directory is a standard temporary storage location on Linux servers
REPORTS_DIR = '/tmp/generated_reports'
os.makedirs(REPORTS_DIR, exist_ok=True)

def get_next_patient_sequence():
    """Atomically increments a counter in DynamoDB for unique IDs."""
    try:
        response = table.update_item(
            Key={'PatientId': 'sequence_counter'},
            UpdateExpression="ADD current_id :inc",
            ExpressionAttributeValues={':inc': 1},
            ReturnValues="UPDATED_NEW"
        )
        return int(response['Attributes']['current_id'])
    except ClientError as e:
        # If the counter doesn't exist, this is the first run. Create it.
        # This error message is specific to DynamoDB's update expression behavior.
        if 'The provided expression refers to an attribute that does not exist' in str(e):
             table.put_item(Item={'PatientId': 'sequence_counter', 'current_id': 1})
             return 1
        else:
            raise

def calculate_age(dob_str):
    try:
        dob = datetime.datetime.strptime(dob_str, "%Y-%m-%d").date()
        today = datetime.date.today()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    except (ValueError, TypeError):
        return "N/A"

def estimate_wait_time(priority_level):
    if priority_level == "High": return "5 - 15 minutes"
    elif priority_level == "Medium": return "15 - 45 minutes"
    else: return "45 - 90 minutes"

# --- API Endpoints ---
@app.route('/api/submit', methods=['POST'])
def handle_submission():
    try:
        patient_data = request.get_json()
        submission_timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()
        
        sequence_num = get_next_patient_sequence()
        date_str = datetime.datetime.now().strftime("%Y%m%d")
        patient_id = f"P{date_str}-{sequence_num:04d}"
        
        patient_data['age'] = calculate_age(patient_data.get('dob'))
        priority_info = analyze_priority(patient_data.get('symptoms', []))
        estimated_wait = estimate_wait_time(priority_info[0])
        waiting_token = f"A-{sequence_num}"
        
        pdf_filename = f"{patient_id}.pdf"
        pdf_filepath = os.path.join(REPORTS_DIR, pdf_filename)
        
        # 1. Generate the PDF in the temporary local directory
        create_patient_report(
            patient_data=patient_data, patient_id=patient_id, token=waiting_token,
            priority_info=priority_info, estimated_wait=estimated_wait,
            submission_time=datetime.datetime.now().strftime("%Y-%m-%d %I:%M:%S %p"),
            filename=pdf_filepath
        )

        # 2. Upload the PDF to the S3 bucket
        s3_key = f"reports/{pdf_filename}"
        s3_client.upload_file(pdf_filepath, S3_BUCKET_NAME, s3_key)
        print(f"✅ PDF for {patient_id} uploaded to S3 bucket '{S3_BUCKET_NAME}'.")
        
        # 3. Delete the temporary local PDF file
        os.remove(pdf_filepath)
        
        # 4. Save patient metadata to DynamoDB
        item_to_save = {
            'PatientId': patient_id,
            'SubmissionTime': submission_timestamp,
            'FormData': patient_data, # Store all form data
            'Priority': priority_info[0],
            'Status': 'Waiting',
            'ReportS3Key': s3_key # Store the location of the PDF in S3
        }
        table.put_item(Item=item_to_save)
        print(f"✅ Data for {patient_id} saved to DynamoDB.")

        return jsonify({"status": "success", "patientId": patient_id}), 200
    except Exception as e:
        print(f"❌ Error processing submission: {e}")
        return jsonify({"status": "error", "message": "An internal error occurred."}), 500

@app.route('/api/patients', methods=['GET'])
def get_patients():
    try:
        response = table.scan() # Note: Scan is inefficient for large tables
        items = response.get('Items', [])
        
        # Filter out the internal sequence_counter item
        patients = [item for item in items if item.get('PatientId') != 'sequence_counter']
        
        # Re-format data for the frontend
        formatted_patients = []
        for p in patients:
            form_data = p.get('FormData', {})
            formatted_patients.append({
                "patientId": p['PatientId'],
                "name": form_data.get('name'),
                "priority": p.get('Priority'),
                "token": f"A-{int(p['PatientId'].split('-')[1])}",
                "submissionTime": p['SubmissionTime'],
                "status": p.get('Status')
            })
        
        formatted_patients.sort(key=lambda x: x['submissionTime'], reverse=True)
        return jsonify(formatted_patients)
    except Exception as e:
        print(f"❌ Error fetching patients: {e}")
        return jsonify([]), 500

@app.route('/api/patients/<patient_id>/status', methods=['POST'])
def update_patient_status(patient_id):
    new_status = request.get_json().get('status')
    table.update_item(
        Key={'PatientId': patient_id},
        UpdateExpression="SET #s = :status",
        ExpressionAttributeNames={'#s': 'Status'},
        ExpressionAttributeValues={':status': new_status}
    )
    return jsonify({"status": "success"})

@app.route('/api/reports/<patient_id>/url', methods=['GET'])
def get_report_url(patient_id):
    try:
        s3_key = f"reports/{patient_id}.pdf"
        # Generate a presigned URL that is valid for 1 hour (3600 seconds)
        url = s3_client.generate_presigned_url(
            'get_object',
            Params={'Bucket': S3_BUCKET_NAME, 'Key': s3_key},
            ExpiresIn=3600
        )
        return jsonify({'url': url})
    except Exception as e:
        print(f"❌ Error generating presigned URL for {patient_id}: {e}")
        return jsonify({"error": "Could not generate report link."}), 404

# This old endpoint is no longer used but is kept for reference.
@app.route('/reports/<filename>', methods=['GET'])
def get_report_legacy(filename):
    return jsonify({"error": "This endpoint is deprecated. Please use the /api/reports/<patient_id>/url endpoint."}), 404

if __name__ == '__main__':
    # This block allows us to run the app locally for development
    app.run(host='0.0.0.0', port=5000, debug=True)
