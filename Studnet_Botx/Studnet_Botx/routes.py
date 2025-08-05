from flask import make_response
from google.cloud import dialogflow 
import jwt 
from datetime import datetime, timedelta     
import base64
import uuid
from config import Config
AWS_ACCESS_KEY_ID = Config.AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY = Config.AWS_SECRET_ACCESS_KEY
AWS_REGION = Config.AWS_REGION
S3_BUCKET = Config.S3_BUCKET
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from db import db
from models import Admin, Student, CGPA, Attendance,Parent,ExtracurricularActivity, PlacementCoordinator
from datetime import datetime
import boto3
from flask import current_app as app
routes_bp = Blueprint('routes', __name__)
admin_bp = Blueprint('admin', __name__)
s3_client = boto3.client("s3", aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_access_key=AWS_SECRET_ACCESS_KEY, region_name=AWS_REGION)
rekognition_client = boto3.client("rekognition", aws_access_key_id=AWS_ACCESS_KEY_ID, aws_secret_access_key=AWS_SECRET_ACCESS_KEY, region_name=AWS_REGION)
JWT_SECRET = 'SRKR@123'
JWT_ALGORITHM = 'HS256'
JWT_EXP_DELTA_HOURS = 2


@routes_bp.route('/')
def index():
    return render_template('index.html')

@routes_bp.route('/studentlogin')
def student_login():
    return render_template('studentlogin.html')

@routes_bp.route('/studentsignup')
def student_signup():
    return render_template('student_signup.html')

@routes_bp.route('/signup', methods=['POST'])
def signup():
    data = request.form
    hashed_password = generate_password_hash(data['password'], method='pbkdf2:sha256')
    new_student = Student(
        first_name=data['first_name'],
        middle_name=data.get('middle_name'),
        last_name=data['last_name'],
        phone_number=data['phone_number'],
        email=data['email'],
        branch=data['branch'],
        password=hashed_password
    )
    db.session.add(new_student)
    db.session.commit()
    return redirect(url_for('routes.signup_success'))

@routes_bp.route('/signup_success')
def signup_success():
    return render_template('signup_success.html')

@routes_bp.route('/login', methods=['POST'])
def login():
    data = request.form
    student = Student.query.filter_by(email=data['email']).first()
    if student and check_password_hash(student.password, data['password']):
        session['student_id'] = student.id
        session['student_first_name'] = student.first_name
        return redirect(url_for('routes.student_dashboard'))
    return jsonify({'message': 'Invalid credentials'}), 401

@routes_bp.route('/student_dashboard')
def student_dashboard():
    first_name = session.get('student_first_name', 'Student')
    return render_template('Studentdashboard.html', first_name=first_name)

@routes_bp.route('/check_db', methods=['GET'])
def check_db():
    try:
        student_count = Student.query.count()
        return jsonify({'message': 'Database connection successful', 'student_count': student_count}), 200
    except Exception as e:
        return jsonify({'message': 'Database connection failed', 'error': str(e)}), 500

@routes_bp.route('/forgot_password')
def forgot_password():
    return render_template('forgot_password.html')

@routes_bp.route('/reset_password', methods=['POST'])
def reset_password():
    data = request.form
    student = Student.query.filter_by(email=data['email'], phone_number=data['phone_number']).first()
    if student:
        hashed_password = generate_password_hash(data['new_password'], method='pbkdf2:sha256')
        student.password = hashed_password
        db.session.commit()
        return redirect(url_for('routes.student_login'))
    return jsonify({'message': 'Invalid email or phone number'}), 401

@routes_bp.route('/current_date')
def current_date():
    return jsonify({'date': datetime.now().strftime('%Y-%m-%d')})

@routes_bp.route('/attendance_data')
def attendance_data():
    student_id = session.get('student_id')
    if not student_id:
        return jsonify({'message': 'Unauthorized'}), 401

    attendance = Attendance.query.filter_by(student_id=student_id).first()
    if not attendance:
        return jsonify({'message': 'No attendance data found'}), 404

    data = {
        'present': attendance.percentage,  # Assuming 'percentage' is the attendance percentage
        'absent': 100 - attendance.percentage,
        'late': 0  # Assuming no data for 'late'
    }
    return jsonify(data)

@routes_bp.route('/my_dashboard')
def my_dashboard():
    return render_template('my_dashboard.html')

@admin_bp.route('/admin_signup', methods=['GET', 'POST'])
def admin_signup():
    if request.method == 'POST':
        first_name = request.form.get('firstname')
        last_name = request.form.get('lastname')
        email = request.form.get('mailid')
        password = request.form.get('password')

        print(f"Received data: {first_name}, {last_name}, {email}, {password}")  # Debug statement

        if not first_name or not last_name or not email or not password:
            flash('All fields are required.', 'danger')
            return redirect(url_for('admin.admin_signup'))

        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        try:
            new_admin = Admin(first_name=first_name, last_name=last_name, email=email, password=hashed_password)
            db.session.add(new_admin)
            db.session.commit()
            flash('Admin registered successfully!', 'success')
            print("Admin registered successfully")  # Debug statement
            return redirect(url_for('admin.admin_login'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error saving admin: {e}', 'danger')
            print(f"Error: {e}")  # Debug statement
            return redirect(url_for('admin.admin_signup'))

    return render_template('Admin_Signup.html')

@admin_bp.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        admin = Admin.query.filter_by(email=email).first()

        if admin and check_password_hash(admin.password, password):
            session['admin_logged_in'] = True
            session['admin_id'] = admin.id
            flash('Login successful!', 'success')
            return redirect(url_for('admin.admin_dashboard'))
        else:
            flash('Invalid credentials, please try again.', 'danger')

    return render_template('admin_login.html')

@admin_bp.route('/admin_dashboard')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin.admin_login'))

    students = Student.query.all()
    return render_template('Admin_dashboard.html', students=students)

@admin_bp.route('/remove_student', methods=['POST'])
def remove_student():
    student_id = request.form.get('studentId')
    if not student_id:
        flash('Student ID is required.', 'danger')
        return redirect(url_for('admin.admin_dashboard'))

    student = Student.query.get(student_id)
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('admin.admin_dashboard'))

    try:
        db.session.delete(student)
        db.session.commit()
        flash('Student removed successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error removing student: {e}', 'danger')

    return redirect(url_for('admin.admin_dashboard'))
@admin_bp.route('/add_cgpa', methods=['POST'])

def add_cgpa():
    student_id = request.form.get('studentId')
    semester = request.form.get('semester')
    cgpa = request.form.get('cgpa')

    if not student_id or not semester or not cgpa:
        flash('All fields are required.', 'danger')
        return redirect(url_for('admin.admin_dashboard'))

    student = Student.query.get(student_id)
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('admin.admin_dashboard'))

    try:
        new_cgpa = CGPA(student_id=student_id, semester=semester, cgpa=cgpa)
        db.session.add(new_cgpa)
        db.session.commit()
        flash('CGPA added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding CGPA: {e}', 'danger')

    return redirect(url_for('admin.admin_dashboard'))

@admin_bp.route('/add_attendance', methods=['POST'])
def add_attendance():
    student_id = request.form.get('studentId')
    percentage = request.form.get('percentage')

    if not student_id or not percentage:
        flash('All fields are required.', 'danger')
        return redirect(url_for('admin.admin_dashboard'))

    student = Student.query.get(student_id)
    if not student:
        flash('Student not found.', 'danger')
        return redirect(url_for('admin.admin_dashboard'))

    try:
        new_attendance = Attendance(student_id=student_id, percentage=percentage)
        db.session.add(new_attendance)
        db.session.commit()
        flash('Attendance added successfully!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding attendance: {e}', 'danger')

    return redirect(url_for('admin.admin_dashboard'))

@routes_bp.route('/dashboard')
def dashboard():
    return render_template('studentdashboard.html')

@routes_bp.route("/face-signup", methods=["POST"])
def face_signup():
    app.logger.debug("Received face signup request")
    data = request.json
    student_id = data.get("student_id")
    email = data.get("email")
    image_data = base64.b64decode(data.get("image").split(",")[1])
    if not student_id or not email or not image_data:
        app.logger.error("Missing required fields")
        return jsonify({"error": "Missing required fields"}), 400

    # Check if student exists
    student = Student.query.get(student_id)
    if not student:
        app.logger.error("Student ID does not exist")
        return jsonify({"error": "Student ID does not exist"}), 400

    # Generate a unique filename
    image_name = f"faces/{uuid.uuid4()}.jpg"

    # Upload the image to S3
    s3_client.put_object(Bucket=S3_BUCKET, Key=image_name, Body=image_data, ContentType="image/jpeg")

    # S3 URL Generation for the uploaded image
    s3_url = f"https://{S3_BUCKET}.s3.{AWS_REGION}.amazonaws.com/{image_name}"

    # Ensure the collection exists
    collection_id = "your-face-collection"
    try:
        rekognition_client.describe_collection(CollectionId=collection_id)
    except rekognition_client.exceptions.ResourceNotFoundException:
        rekognition_client.create_collection(CollectionId=collection_id)

    # Index the face in AWS Rekognition Collection
    response = rekognition_client.index_faces(
        CollectionId=collection_id,
        Image={"S3Object": {"Bucket": S3_BUCKET, "Name": image_name}},
        ExternalImageId=student_id,
        DetectionAttributes=["ALL"]
    )
    
    if response["ResponseMetadata"]["HTTPStatusCode"] != 200:
        app.logger.error("Error indexing face")
        return jsonify({"error": "Error indexing face"}), 500

    # Store parent signup details in PostgreSQL
    with app.app_context():
        new_parent = Parent(student_id=student_id, email=email, face_image_url=s3_url)
        db.session.add(new_parent)
        db.session.commit()

    app.logger.debug("Parent signed up successfully")
    return jsonify({"message": "Parent signed up successfully!"}), 201

@routes_bp.route("/face-login", methods=["POST"])
def face_login():
    app.logger.debug("Received face login request")
    try:
        data = request.json
        student_id = data.get("student_id")
        image_data = base64.b64decode(data.get("image").split(",")[1])

        if not student_id or not image_data:
            app.logger.error("Missing required fields")
            return jsonify({"error": "Missing required fields"}), 400

        # Check if student exists
        student = Student.query.filter_by(id=student_id).first()
        if not student:
            app.logger.error("Student ID does not exist")
            return jsonify({"error": "Student ID does not exist"}), 400

        # AWS Rekognition Client
        rekognition_client = boto3.client(
            "rekognition",
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )

        # Search for face match in AWS Rekognition
        collection_id = "your-face-collection"
        try:
            response = rekognition_client.search_faces_by_image(
                CollectionId=collection_id,
                Image={"Bytes": image_data},
                MaxFaces=1,
                FaceMatchThreshold=90
            )
        except rekognition_client.exceptions.ResourceNotFoundException:
            app.logger.error("Face collection does not exist")
            return jsonify({"error": "Face collection does not exist"}), 500

        # If no face match found
        if not response["FaceMatches"]:
            app.logger.error("Face not recognized")
            return jsonify({"error": "Face not recognized!"}), 401

        # Get the recognized student ID from Rekognition
        matched_face_id = response["FaceMatches"][0]["Face"]["ExternalImageId"]
        app.logger.debug(f"Matched face ID: {matched_face_id}")
        if matched_face_id != str(student_id):
            app.logger.error("Student ID does not match Face ID")
            return jsonify({"error": "Student ID does not match Face ID!"}), 401

        # Store student_id in session for authentication
        session["student_id"] = student_id

        payload = {
            "student_id": student_id,
            "exp": datetime.utcnow() + timedelta(hours=JWT_EXP_DELTA_HOURS)
        }
        token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


        # Create response object and set cookie
        app.logger.debug("Login successful")
        response = make_response(jsonify({"message": "Login successful!", "redirect": url_for('routes.parent_dashboard')}))
        response.set_cookie("auth_token", token, secure=True, samesite="Strict")
        return response

    except Exception as e:
        app.logger.error(f"Login Error: {e}")
        return jsonify({"error": "An internal error occurred. Please try again later."}), 500

@routes_bp.route('/parent_dashboard')
def parent_dashboard():
    return render_template('parent_dashboard.html')

@routes_bp.route("/get-student-name", methods=["GET"])
def get_student_name():
    if "student_id" not in session:
        return jsonify({"error": "Not logged in"}), 401

    student_id = session["student_id"]
    student = Student.query.filter_by(id=student_id).first()

    if student:
        return jsonify({"student_name": student.first_name})
    else:
        return jsonify({"error": "Student not found"}), 404



@routes_bp.route("/dialogflow_webhook", methods=["GET", "POST"])
def dialogflow_webhook():
    data = request.get_json(force=True)
    token = data.get("originalDetectIntentRequest", {}).get("payload", {}).get("userId")

    if not token:
        return jsonify({"fulfillmentText": "You are not logged in. Please log in first."})
    
    try:
        decoded = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        student_id = decoded.get("student_id")
    except jwt.ExpiredSignatureError:
        return jsonify({"fulfillmentText": "Session expired. Please log in again."})
    except jwt.InvalidTokenError:
        return jsonify({"fulfillmentText": "Invalid token. Please log in again."})

    # Handling the Dialogflow request
    data = request.get_json(force=True)
    intent = data.get("queryResult", {}).get("intent", {}).get("displayName", "")
    parameters = data.get("queryResult", {}).get("parameters", {})

    # Try to get the semester parameter; it might be missing.
    semester_param = parameters.get("semester")
    fulfillment_text = "I'm sorry, I couldn't process your request."

    if intent == "Get_cgpa":
        cgpa_entries = CGPA.query.filter_by(student_id=student_id).all()
        cgpa_list = [entry.cgpa for entry in cgpa_entries if entry.cgpa is not None]
        if cgpa_list:
            avg_cgpa = sum(cgpa_list) / len(cgpa_list)
            fulfillment_text = f"The average CGPA of the student is {avg_cgpa:.2f}"
        else:
            fulfillment_text = "No CGPA data found."
    elif intent == "Get_Attendance":
        attendance = Attendance.query.filter_by(student_id=student_id).first()
        if attendance:
            fulfillment_text = f" Attendance percentage is {attendance.percentage}"
        else:
            fulfillment_text = "No attendance data found."
    elif intent == "Get_SGPA":
        semester_param = parameters.get("semester")
        if not semester_param:
            fulfillment_text = "Please provide a semester number."
        else:
            try:
                semester = int(semester_param)
                sgpa = CGPA.query.filter_by(student_id=student_id, semester=semester).first()
                if sgpa:
                    fulfillment_text = f"Your SGPA for semester {semester} is {sgpa.cgpa}"
                else:
                    fulfillment_text = f"No SGPA data found for semester {semester}."
            except (ValueError, TypeError):
                fulfillment_text = "Invalid semester number."
    elif intent == "extracircularactivitites_get":
        activities = ExtracurricularActivity.query.filter_by(student_id=student_id).all()
        if activities:
            activity_list = [
                f"{activity.activity_name}: {activity.achievement_details or 'No details available'}"
                for activity in activities
            ]
            fulfillment_text = "Here are your extracurricular activities:\n" + "\n".join(activity_list)
        else:
            fulfillment_text = "No extracurricular activities found in your records."
    elif intent == "Get_Placement_Co_ordinator":
        student = Student.query.filter_by(id=student_id).first()
        if not student:
            fulfillment_text = "Student not found."
        else:
            branch_name = student.branch
            coordinators = PlacementCoordinator.query.filter_by(branch_name=branch_name).all()
            if coordinators:
                coordinator_details = "\n".join(
                    [f"{coordinator.name}: {coordinator.phone_number}" for coordinator in coordinators]
                )
                fulfillment_text = f"Placement Coordinators for {branch_name}:\n{coordinator_details}"
            else:
                fulfillment_text = f"No Placement Coordinators found for {branch_name}."
    elif intent == "Placement_report":
        cgpa_entries = CGPA.query.filter_by(student_id=student_id).all()
        cgpa_list = [entry.cgpa for entry in cgpa_entries if entry.cgpa is not None]
        if cgpa_list:  # Check to avoid division by zero
            avg_cgpa = sum(cgpa_list) / len(cgpa_list)
            if avg_cgpa < 6.0:
                fulfillment_text = "Student is not eligible for placements."
            elif 6.0 <= avg_cgpa < 7.0:
                fulfillment_text = "Student is eligible for Servicebased companies like TCS, Infosys, Wipro, HCL, etc ......"
            elif 7.0 <= avg_cgpa < 10.0:
                fulfillment_text = "Student is eligible for Product based companies like Amazon, Microsoft, Google, and cutting edge AI Software companies and startups."
            else:
                fulfillment_text = "Invalid CGPA data."
        else:
            fulfillment_text = "No CGPA data found."
    else:
        fulfillment_text = "I'm sorry, I couldn't process your request."

    # Final return statement to send the JSON response
    return jsonify({"fulfillmentText": fulfillment_text})
