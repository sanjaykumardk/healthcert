# HealthCert - Patient Triage & Report System

HealthCert is a full-stack, cloud-native web application designed for a clinical setting. It allows for the digital intake of patient information, provides automatic priority triage, and securely generates on-demand PDF reports for medical staff.

This project is built from the ground up, starting with a local Python server and migrating to a fully deployed application on AWS, demonstrating a real-world cloud deployment workflow.

## Key Features

* **Patient Intake Form:** A clean, user-friendly HTML form for submitting patient demographics, symptoms, and medical history.
* **Automatic Triage:** A Python backend analyzes reported symptoms to assign a "High," "Medium," or "Low" priority level to new patients.
* **Dynamic PDF Generation:** On submission, the server dynamically creates a formal PDF report (using `fpdf2`) complete with patient data and a QR code.
* **Doctor's Dashboard:** A real-time command center for doctors to view, manage, and complete patient cases. It features:
    * An "Active Patients" queue for a doctor's personal workload.
    * A main "Waiting Queue" for all incoming patients.
    * A "Completed Log" for historical records.
* **Cloud-Native Storage:** All patient metadata is stored in a scalable **DynamoDB** table, and all generated PDF reports are securely stored in an **S3 bucket**.
* **Secure Report Access:** PDF reports are accessed via secure, temporary "presigned URLs," ensuring patient data remains private.

## Architecture & Tech Stack

This project uses a decoupled, cloud-based architecture.

### 1. Frontend
* **HTML5**
* **CSS3** (Pure CSS for styling)
* **JavaScript (ES6+)** (Uses `fetch` to make asynchronous API calls to the backend)

### 2. Backend
* **Python (Flask):** A lightweight micro-framework for the API.
* **fpdf2 & qrcode:** Python libraries for generating PDF reports and QR codes.
* **Boto3:** The AWS SDK for Python, used to communicate with S3 and DynamoDB.

### 3. Cloud Infrastructure (AWS)
* **Amazon EC2 (EC2):** A virtual server (t2.micro) that hosts the live Python (Flask) backend application.
* **Amazon S3 (Simple Storage Service):** Provides low-cost, durable object storage for all generated PDF reports.
* **Amazon DynamoDB:** A high-performance, serverless NoSQL database for storing all patient metadata, status, and S3 file locations.
* **AWS IAM (Identity and Access Management):** Provides a secure EC2 role, allowing the server to access other AWS services without storing any secret keys in the code.

## How to Run

This application consists of a cloud-hosted backend and a locally-run frontend.

### 1. Backend (On EC2 Server)

The server is deployed on an AWS EC2 instance.

1.  **Connect to the server:**
    ```bash
    ssh -i "your-key.pem" ec2-user@YOUR_PUBLIC_IP
    ```
2.  **Navigate to the project and start the server:**
    ```bash
    cd healthcert
    source venv/bin/activate
    
    # Run the server persistently in the background
    nohup python3 backend/src/app.py &
    
    # Check the logs
    tail -f nohup.out
    ```

### 2. Frontend (On Your Local Machine)

1.  **Clone the repository:**
    ```bash
    git clone [https://github.com/YOUR-USERNAME/healthcert.git](https://github.com/YOUR-USERNAME/healthcert.git)
    cd healthcert
    ```
2.  **Configure the API Address:**
    * Open `frontend/script.js` (for the intake form).
    * Open `frontend/dashboard.script.js` (for the dashboard).
    * In both files, find the `fetch` or `API_BASE_URL` constant and change the IP address from `127.0.0.1` to your EC2 instance's public IP address.
    
    **Example:**
    `const API_BASE_URL = 'http://43.204.29.65:5000/api';`
    
3.  **Run the app:**
    * Simply open the `frontend/index.html` or `frontend/dashboard.html` files directly in your web browser.

## AWS Resource Configuration

* **DynamoDB Table:** `HealthCert-PatientData` (Partition Key: `PatientId`)
* **S3 Bucket:** `YOUR-UNIQUE-BUCKET-NAME`
* **EC2 Security Group (Firewall):**
    * Allow SSH (Port 22) - *Set to "My IP" for security*
    * Allow HTTP (Port 80)
    * Allow Custom TCP (Port 5000) - *For the Flask app*
