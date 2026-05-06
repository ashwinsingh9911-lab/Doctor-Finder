from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import json, os
from flask import request, jsonify
import requests

app = Flask(__name__)
app.secret_key = 'your-very-secret-key'

# File paths
DOCTORS_FILE = "static/data/doctors.json"
USERS_FILE = "static/data/users.json"
SAVED_FILE = "static/data/saved.json"
UPLOAD_FOLDER = "static/uploads"
DOCTORSFILE = "static/data/doctors.json"
CHAT_HISTORY_FILE = "static/data/chat_history.json"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Hardcoded admin shortcut
ADMIN_USER = "ash"
ADMIN_PASSWORD = "ash1234"
ADMIN_USER = "ashwani"
ADMIN_PASSWORD = "ashwani1234"

# ----- Data Load/Save Helpers -----
def load_doctors():
    with open(DOCTORS_FILE, encoding='utf-8') as f:
        return json.load(f)
def loaddoctors():
    with open(DOCTORSFILE, encoding='utf-8') as f:
        return json.load(f)

def save_doctors(doctors):
    with open(DOCTORS_FILE, 'w', encoding='utf-8') as f:
        json.dump(doctors, f, indent=2, ensure_ascii=False)

def save_user(user):
    try:
        with open(USERS_FILE, encoding='utf-8') as f:
            users = json.load(f)
    except:
        users = []
    users.append(user)
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users, f, indent=2)

def get_user(username):
    try:
        with open(USERS_FILE, encoding='utf-8') as f:
            users = json.load(f)
            return next((u for u in users if u["username"] == username), None)
    except:
        return None
    
DOCTOR_REQUESTS_FILE = "static/data/doctor_requests.json"

def load_doctor_requests():
    try:
        with open(DOCTOR_REQUESTS_FILE, encoding='utf-8') as f:
            return json.load(f)
    except:
        return []

def save_doctor_requests(requests):
    with open(DOCTOR_REQUESTS_FILE, 'w', encoding='utf-8') as f:
        json.dump(requests, f, indent=2, ensure_ascii=False)


# -------- Authentication/Favorites --------
@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        # Hardcoded admin shortcut
        if username == ADMIN_USER and password == ADMIN_PASSWORD:
            session.clear()
            session['admin'] = True
            return redirect(url_for('admin_dashboard'))

        user = get_user(username)
        if user and check_password_hash(user["password"], password):
            session.clear()
            session['user'] = username

            # Check if user is a registered doctor and save doctor_id in session
            doctors = load_doctors()
            doctor = next((d for d in doctors if d['name'] == username), None)

            if doctor:
                session['doctor_id'] = doctor['id']

            # Redirect anywhere you want after login, example:
            return redirect(url_for('choose_specialty'))

        flash("Invalid username or password")
        
    return render_template('login.html')


@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        if get_user(username):
            flash("Username already exists")
            return render_template('register.html')
        password = generate_password_hash(request.form['password'])
        save_user({"username": username, "password": password})
        flash("Registration successful. Please log in.")
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('landing'))


@app.route('/explore')
def explore():
    session.clear()
    return redirect(url_for('choose_specialty'))

@app.route('/save_doctor/<int:doctor_id>')
def save_doctor(doctor_id):
    if 'user' not in session:
        flash("Login required to save a doctor.")
        return redirect(url_for('login'))
    username = session['user']
    try:
        with open(SAVED_FILE, encoding='utf-8') as f:
            saved = json.load(f)
    except:
        saved = {}
    saved.setdefault(username, [])
    if doctor_id not in saved[username]:
        saved[username].append(doctor_id)
        with open(SAVED_FILE, 'w', encoding='utf-8') as f:
            json.dump(saved, f)
    flash("Doctor saved to favorites!")
    return redirect(request.referrer or url_for('choose_specialty'))

@app.route('/favorites')
def favorites():
    if 'user' not in session:
        return redirect(url_for('login'))
    username = session['user']
    try:
        with open(SAVED_FILE, encoding='utf-8') as f:
            saved = json.load(f)
        doc_ids = saved.get(username, [])
    except:
        doc_ids = []
    doctors = load_doctors()
    favs = [d for d in doctors if d['id'] in doc_ids]
    return render_template('favorites.html', doctors=favs)

# -------- Main Directory Routes --------
@app.route('/choose_specialty')
def choose_specialty():
    doctors = load_doctors()
    specialties = sorted(set(d['specialty'] for d in doctors))
    cities = sorted(set(d['city'] for d in doctors))
    return render_template(
        'choose_specialty.html',
        specialties=specialties,
        cities=cities,
        doctors=doctors
    )


@app.route('/specialty/<path:specialty>')
def choose_city(specialty):
    doctors = load_doctors()
    cities = sorted(set(d['city'] for d in doctors if d['specialty'].lower() == specialty.lower()))
    return render_template('choose_city.html', specialty=specialty, cities=cities)


@app.route('/specialty/<path:specialty>/city/<path:city>')
def doctor_list(specialty, city):
    doctors = load_doctors()
    filtered = [
        d for d in doctors 
        if d['specialty'].lower() == specialty.lower() and d['city'].lower() == city.lower()
    ]
    specialties = sorted(set(d['specialty'] for d in doctors))
    cities = sorted(set(d['city'] for d in doctors if d['specialty'].lower() == specialty.lower()))
    return render_template('doctor_list.html', doctors=filtered, specialty=specialty, city=city, specialties=specialties, cities=cities)


@app.route('/doctor/<int:doc_id>')
def doctor_profile(doc_id):
    doctors = load_doctors()
    doctor = next((d for d in doctors if d['id'] == doc_id), None)
    return render_template('doctor_profile.html', doctor=doctor)

# -------- Admin CRUD --------
@app.route('/admin')
def admin_dashboard():
    if not session.get('admin'):
        return redirect(url_for('login'))
    doctors = load_doctors()
    specialties = sorted({doc['specialty'] for doc in doctors})
    cities = sorted({doc['city'] for doc in doctors})
    return render_template('admin_dashboard.html', doctors=doctors, specialties=specialties, cities=cities)


@app.route('/admin/add', methods=['GET', 'POST'])
def admin_add_doctor():
    if not session.get('admin'):
        return redirect(url_for('login'))
    if request.method == 'POST':
        doctors = load_doctors()
        profile_pic = 'https://robohash.org/default.png?size=50x50&set=set1'
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename:
                filename = secure_filename(file.filename)
                file.save(os.path.join(UPLOAD_FOLDER, filename))
                profile_pic = url_for('static', filename=f'uploads/{filename}')
        next_id = max([d['id'] for d in doctors], default=0) + 1
        new_doctor = {
            'id': next_id,
            'name': request.form['name'],
            'specialty': request.form['specialty'],
            'hospital': request.form['hospital'],
            'city': request.form['city'],
            'address': request.form['address'],
            'languages': request.form['languages'],
            'profile_pic': profile_pic,
            'consultation_fee': float(request.form['consultation_fee']),
            'contact': request.form['contact'],
            'email': request.form['email']
        }
        doctors.append(new_doctor)
        save_doctors(doctors)
        flash('Doctor added successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin_add_doctor.html')

@app.route('/admin/edit/<int:doc_id>', methods=['GET', 'POST'])
def admin_edit_doctor(doc_id):
    if not session.get('admin'):
        return redirect(url_for('login'))
    doctors = load_doctors()
    doctor = next((d for d in doctors if d['id'] == doc_id), None)
    if not doctor:
        flash('Doctor not found!', 'error')
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename:
                filename = secure_filename(file.filename)
                file.save(os.path.join(UPLOAD_FOLDER, filename))
                doctor['profile_pic'] = url_for('static', filename=f'uploads/{filename}')
        doctor['name'] = request.form['name']
        doctor['specialty'] = request.form['specialty']
        doctor['hospital'] = request.form['hospital']
        doctor['city'] = request.form['city']
        doctor['address'] = request.form['address']
        doctor['languages'] = request.form['languages']
        doctor['consultation_fee'] = float(request.form['consultation_fee'])
        doctor['contact'] = request.form['contact']
        doctor['email'] = request.form['email']
        save_doctors(doctors)
        flash('Doctor updated successfully!', 'success')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin_edit_doctor.html', doctor=doctor)

@app.route('/admin/delete/<int:doc_id>')
def admin_delete_doctor(doc_id):
    if not session.get('admin'):
        return redirect(url_for('login'))
    doctors = load_doctors()
    doctors = [d for d in doctors if d['id'] != doc_id]
    save_doctors(doctors)
    flash('Doctor deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/remove_saved_doctor/<int:doctor_id>')
def remove_saved_doctor(doctor_id):
    if 'user' not in session:
        flash("Login required to modify favorites.")
        return redirect(url_for('login'))
    username = session['user']
    try:
        with open(SAVED_FILE, encoding='utf-8') as f:
            saved = json.load(f)
    except:
        saved = {}
    if username in saved and doctor_id in saved[username]:
        saved[username].remove(doctor_id)
        with open(SAVED_FILE, 'w', encoding='utf-8') as f:
            json.dump(saved, f)
        flash("Doctor removed from favorites.", "success")
    return redirect(request.referrer or url_for('favorites'))

from flask import request, jsonify
import requests

@app.route('/ai_assistant_chat', methods=['POST'])
def ai_assistant_chat():
    username = session.get('user')
    if not username:
        return jsonify({'answer': 'Please log in to chat.'})

    data = request.get_json()
    question = data.get('question', '')

    history = load_chat_history(username)
    history.append({"role": "user", "message": question})

    greetings = ["hello", "hi", "hey", "good morning", "good evening"]
    if question.strip().lower() in greetings:
        answer = "Hello! I'm your medical assistant. Please tell me your symptoms, and I'll try to suggest which kind of doctor may be appropriate for you."
    else:
        prompt = (
            "You are a friendly medical AI assistant. "
            "If the user's message contains only greetings, just respond with a polite hello and offer to help. "
            "Otherwise, briefly explain what their main symptoms could mean (in common conditions, not rare or dangerous ones) and recommend one or more medical specialties to consult. "
            "Be concise—no diagnosis or treatment! Just information. "
            f"User's input: {question}\nAssistant:"
        )
        payload = {"model": "medllama2", "prompt": prompt, "stream": False}
        try:
            resp = requests.post("http://localhost:11434/api/generate", json=payload, timeout=60)
            response_json = resp.json()
            answer = response_json.get('response', resp.text)
            if not answer.strip():
                answer = "Sorry, the AI didn't reply."
        except Exception as e:
            answer = "Sorry, unable to reach the AI assistant at this time."

    history.append({"role": "assistant", "message": answer})
    save_chat_history(username, history)

    return jsonify({'answer': answer})

@app.route('/doctor_join')
def doctor_join_redirect():
    if not session.get('user'):
        # Not logged in, save next url and send to login
        return redirect(url_for('login', next=request.url))
    return redirect(url_for('doctor_join_form'))

@app.route('/doctor_register', methods=['GET', 'POST'])
def doctor_join_form():
    if not session.get('user'):
        return redirect(url_for('login', next=url_for('doctor_join_form')))
    doctors = load_doctors()
    specialties = sorted(set(d['specialty'] for d in doctors))
    cities = sorted(set(d['city'] for d in doctors))

    if request.method == 'POST':
        requests = load_doctor_requests()
        data = {
            "id": max([r['id'] for r in requests], default=0) + 1,
            "name": request.form['name'],
            "specialty": request.form['specialty'],
                'registration_number': request.form['registration_number'],
    'registration_year': request.form['registration_year'],
            "hospital": request.form['hospital'],
            "city": request.form['city'],
            "address": request.form['address'],
            "languages": request.form['languages'],
            "profile_pic": "",  # optional: handle uploaded pics similar to admin_add_doctor
            "consultation_fee": float(request.form['consultation_fee']),
            "contact": request.form['contact'],
            "email": request.form['email'],
            "achievements": request.form.get('achievements', ''),
            "status": "pending"
        }
        requests.append(data)
        save_doctor_requests(requests)
        flash("Your request has been sent for admin review.", "success")
        return redirect(url_for('choose_specialty'))

    return render_template(
        'doctor_register.html',
        specialties=specialties,
        cities=cities
    )


@app.route('/admin/doctor_requests')
def admin_doctor_requests():
    if not session.get('admin'):
        return redirect(url_for('login'))
    requests = load_doctor_requests()
    print("Loaded doctor requests:", requests)
    return render_template('doctor_requests.html', requests=requests)


@app.route('/admin/approve_doctor/<int:request_id>')
def admin_approve_doctor(request_id):
    if not session.get('admin'):
        return redirect(url_for('login'))
    requests = load_doctor_requests()
    doctors = load_doctors()
    req = next((r for r in requests if r['id'] == request_id), None)
    if req:
        req['status'] = 'approved'
        # Assign new doctor ID
        next_id = max([d['id'] for d in doctors], default=0) + 1
        new_doc = req.copy()
        new_doc['id'] = next_id
        doctors.append(new_doc)
        save_doctors(doctors)
        # Remove from requests
        requests = [r for r in requests if r['id'] != request_id]
        save_doctor_requests(requests)
        flash(f"Approved doctor request: {req['name']}", "success")
    return redirect(url_for('admin_doctor_requests'))

@app.route('/admin/reject_doctor/<int:request_id>')
def admin_reject_doctor(request_id):
    if not session.get('admin'):
        return redirect(url_for('login'))
    requests = load_doctor_requests()
    req = next((r for r in requests if r['id'] == request_id), None)
    if req:
        requests = [r for r in requests if r['id'] != request_id]
        save_doctor_requests(requests)
        flash(f"Rejected doctor request: {req['name']}", "info")
    return redirect(url_for('admin_doctor_requests'))

@app.context_processor
def inject_user_doctor_status():
    if not session.get('user'):
        return dict(user_request=None, user_doctor=None)
    username = session.get('user')
    requests = load_doctor_requests()
    doctors = load_doctors()
    user_request = next((r for r in requests if r['name'] == username), None)
    user_doctor = next((d for d in doctors if d['name'] == username), None)
    return dict(user_request=user_request, user_doctor=user_doctor)

@app.route('/doctor/profile/edit', methods=['GET', 'POST'])
def doctor_profile_edit():
    if 'user' not in session:
        return redirect(url_for('login'))
    username = session['user']
    doctors = load_doctors()
    doctor = next((d for d in doctors if d['name'] == username), None)
    if not doctor:
        flash("Doctor profile not found.", "error")
        return redirect(url_for('doctor_join_redirect'))
    if request.method == 'POST':
        # Update doctor info here, validate and save
        doctor['specialty'] = request.form['specialty']
        doctor['hospital'] = request.form['hospital']
        doctor['city'] = request.form['city']
        # ... update other fields ...
        save_doctors(doctors)
        flash("Profile updated successfully.", "success")
        return redirect(url_for('doctor_profile_edit'))
    return render_template('doctor_profile_edit.html', doctor=doctor)

@app.route('/doctor_join_status')
def doctor_join_status():
    if 'user' not in session:
        return redirect(url_for('login'))
    username = session['user']
    requests = load_doctor_requests()
    user_request = next((r for r in requests if r['name'] == username), None)
    if not user_request:
        flash("No doctor join request found.", "info")
        return redirect(url_for('doctor_join_redirect'))
    return render_template('doctor_join_status.html', request=user_request)
@app.route('/book_appointment/<int:doctor_id>', methods=['GET'])
def book_appointment(doctor_id):
    doctors = loaddoctors()
    doctor = next((d for d in doctors if d['id'] == doctor_id), None)
    if not doctor:
        flash('Doctor not found.', 'error')
        return redirect(url_for('choosespecialty'))
    return render_template('book_appointment.html', doctor=doctor)
@app.route('/submit_appointment/<int:doctor_id>', methods=['POST'])
def submit_appointment(doctor_id):
    user_name = request.form['user_name']
    patient_name = request.form['patient_name']
    contact_number = request.form['contact_number']
    # Load existing appointments or initialize
    try:
        with open('static/data/appointments.json', 'r', encoding='utf-8') as f:
            appointments = json.load(f)
    except:
        appointments = []

    appointment = {
        'id': len(appointments) + 1,
        'doctor_id': doctor_id,
        'user_name': user_name,
        'patient_name': patient_name,
        'contact_number': contact_number,
        'status': 'Pending'
    }
    appointments.append(appointment)
    with open('static/data/appointments.json', 'w', encoding='utf-8') as f:
        json.dump(appointments, f, indent=4, ensure_ascii=False)

    # Flash message handled via script below for popup
    return render_template('appointment_success.html')
@app.route('/doctor_appointments/<int:doctor_id>', methods=['GET'])
def doctor_appointments(doctor_id):
    doctors = loaddoctors()
    doctor = next((d for d in doctors if d['id'] == doctor_id), None)
    if not doctor:
        flash('Doctor not found.', 'error')
        return redirect(url_for('choosespecialty'))
    try:
        with open('static/data/appointments.json', 'r', encoding='utf-8') as f:
            appointments = json.load(f)
    except:
        appointments = []
    doctor_appointments = [appt for appt in appointments if appt['doctor_id'] == doctor_id]
    return render_template('doctor_appointments.html', doctor=doctor, appointments=doctor_appointments)
@app.route('/process_appointment/<int:appointment_id>/<int:doctor_id>', methods=['POST'])
def process_appointment(appointment_id, doctor_id):
    try:
        with open('static/data/appointments.json', 'r', encoding='utf-8') as f:
            appointments = json.load(f)
    except:
        appointments = []

    for appt in appointments:
        if appt['id'] == appointment_id:
            appt['status'] = 'Processed'
            break

    with open('static/data/appointments.json', 'w', encoding='utf-8') as f:
        json.dump(appointments, f, indent=4, ensure_ascii=False)

    flash('Appointment processed successfully.', 'success')
    return redirect(url_for('doctor_appointments', doctor_id=doctor_id))

def is_registered_doctor():
    if 'user' not in session:
        print("No user logged in")
        return False
    username = session['user']
    doctors = loaddoctors()
    result = any(doc.get('name') == username for doc in doctors)
    print(f"Check if {username} is registered doctor: {result}")
    return result

@app.context_processor
def inject_doctor_status():
    return dict(user_is_registered_doctor=is_registered_doctor())
CHAT_HISTORY_FILE = "static/data/chat_history.json"

def load_chat_history(username):
    try:
        with open(CHAT_HISTORY_FILE, 'r', encoding='utf-8') as f:
            all_histories = json.load(f)
        return all_histories.get(username, [])
    except Exception as e:
        print(f"Error loading chat history: {e}")
        return []

def save_chat_history(username, history):
    try:
        with open(CHAT_HISTORY_FILE, 'r', encoding='utf-8') as f:
            all_histories = json.load(f)
    except Exception as e:
        print(f"Error loading chat history file: {e}")
        all_histories = {}

    all_histories[username] = history
    try:
        with open(CHAT_HISTORY_FILE, 'w', encoding='utf-8') as f:
            json.dump(all_histories, f, indent=4)
    except Exception as e:
        print(f"Error saving chat history: {e}")
@app.route('/get_chat_history', methods=['GET'])
def get_chat_history():
    username = session.get('user')
    if not username:
        return jsonify([])  # No history for guests
    history = load_chat_history(username)
    return jsonify(history)


if __name__ == '__main__':
    app.run(debug=True)

