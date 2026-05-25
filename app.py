import os
import json
import hashlib
import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

# Configuration
app = Flask(__name__)
app.config['SECRET_KEY'] = 'academic_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///blue_carbon.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# --- Constants ---
MANGROVE_RATE = 6  # tons CO2 / hectare / year
SEAGRASS_RATE = 3  # tons CO2 / hectare / year

# --- Database Models ---

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(20), nullable=False) # 'OWNER' or 'VERIFIER'

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    ecosystem_type = db.Column(db.String(50), nullable=False)
    area = db.Column(db.Float, nullable=False)
    location = db.Column(db.String(100), nullable=False)
    carbon_captured = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default='PENDING') # PENDING, VERIFIED, REJECTED
    rejection_reason = db.Column(db.String(255), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    
    owner = db.relationship('User', backref=db.backref('projects', lazy=True))

class Ledger(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=False)
    verified_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    previous_hash = db.Column(db.String(64), nullable=False)
    current_hash = db.Column(db.String(64), nullable=False)
    verification_data = db.Column(db.Text, nullable=False) # JSON string
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    project = db.relationship('Project', backref=db.backref('ledger_entry', uselist=False))
    verifier = db.relationship('User')

class Credit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow)

    project = db.relationship('Project')
    owner = db.relationship('User', backref='credits')

# --- Helper Functions ---

def calculate_carbon(ecosystem_type, area):
    rate = 0
    if ecosystem_type == 'Mangrove':
        rate = MANGROVE_RATE
    elif ecosystem_type == 'Seagrass':
        rate = SEAGRASS_RATE
    return area * rate

def calculate_hash(index, previous_hash, timestamp, data):
    value = str(index) + str(previous_hash) + str(timestamp) + str(data)
    return hashlib.sha256(value.encode('utf-8')).hexdigest()

def get_last_block():
    return Ledger.query.order_by(Ledger.id.desc()).first()

# --- Decorators ---

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'role' not in session or session['role'] != role:
                flash('Access denied: You do not have the required permissions.', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# --- Routes: Authentication ---

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role'] # OWNER or VERIFIER
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return redirect(url_for('register'))
        
        new_user = User(name=name, email=email, role=role)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['name'] = user.name
            session['role'] = user.role
            flash(f'Welcome back, {user.name}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

# --- Routes: Main ---

@app.route('/')
def index():
    # Landing page stats
    total_projects = Project.query.count()
    verified_projects = Project.query.filter_by(status='VERIFIED').count()
    total_credits = db.session.query(db.func.sum(Credit.amount)).scalar() or 0
    recent_blocks = Ledger.query.order_by(Ledger.timestamp.desc()).limit(3).all()
    
    return render_template('index.html', 
                           total_projects=total_projects, 
                           verified_projects=verified_projects, 
                           total_credits=total_credits,
                           recent_blocks=recent_blocks)

@app.route('/dashboard')
@login_required
def dashboard():
    if session['role'] == 'OWNER':
        projects = Project.query.filter_by(owner_id=session['user_id']).all()
        credits_earned = db.session.query(db.func.sum(Credit.amount)).filter(Credit.owner_id==session['user_id']).scalar() or 0
        return render_template('dashboard_owner.html', projects=projects, credits_earned=credits_earned)
    elif session['role'] == 'VERIFIER':
        pending_projects = Project.query.filter_by(status='PENDING').all()
        return render_template('dashboard_verifier.html', projects=pending_projects)
    return redirect(url_for('index'))

@app.route('/add', methods=['GET', 'POST'])
@login_required
@role_required('OWNER')
def add_project():
    if request.method == 'POST':
        name = request.form['name']
        ecosystem_type = request.form['ecosystem_type']
        area = float(request.form['area'])
        location = request.form['location']
        
        carbon = calculate_carbon(ecosystem_type, area)
        
        new_project = Project(
            owner_id=session['user_id'],
            name=name,
            ecosystem_type=ecosystem_type,
            area=area,
            location=location,
            carbon_captured=carbon,
            status='PENDING'
        )
        
        db.session.add(new_project)
        db.session.commit()
        
        flash('Project submitted successfully! Waiting for verification.', 'success')
        return redirect(url_for('dashboard'))
        
    return render_template('add_project.html')

@app.route('/approve/<int:project_id>', methods=['POST'])
@login_required
@role_required('VERIFIER')
def approve_project(project_id):
    project = Project.query.get_or_404(project_id)
    
    if project.status != 'PENDING':
        flash('Project is not pending verification.', 'warning')
        return redirect(url_for('dashboard'))
    
    # 1. Update Status
    project.status = 'VERIFIED'
    
    # 2. Blockchain Entry
    last_block = get_last_block()
    previous_hash = last_block.current_hash if last_block else "0" * 64
    
    verification_data = {
        'project_id': project.id,
        'owner_id': project.owner_id,
        'carbon_value': project.carbon_captured,
        'verifier_id': session['user_id']
    }
    json_data = json.dumps(verification_data)
    
    timestamp = datetime.datetime.utcnow()
    index = (last_block.id + 1) if last_block else 1
    current_hash = calculate_hash(index, previous_hash, timestamp, json_data)
    
    new_block = Ledger(
        project_id=project.id,
        verified_by=session['user_id'],
        previous_hash=previous_hash,
        current_hash=current_hash,
        verification_data=json_data,
        timestamp=timestamp
    )
    db.session.add(new_block)
    
    # 3. Issue Credits
    new_credit = Credit(
        project_id=project.id,
        owner_id=project.owner_id,
        amount=project.carbon_captured
    )
    db.session.add(new_credit)
    
    db.session.commit()
    flash('Project Verified! Blockchain updated and Credits issued.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/reject/<int:project_id>', methods=['POST'])
@login_required
@role_required('VERIFIER')
def reject_project(project_id):
    project = Project.query.get_or_404(project_id)
    reason = request.form.get('reason', 'Requirements not met')
    
    project.status = 'REJECTED'
    project.rejection_reason = reason
    db.session.commit()
    
    flash('Project Rejected.', 'info')
    return redirect(url_for('dashboard'))

@app.route('/ledger')
def ledger():
    blocks = Ledger.query.order_by(Ledger.timestamp.desc()).all()
    return render_template('ledger.html', blocks=blocks)

# --- Initialization ---
if __name__ == '__main__':
    with app.app_context():
        # Clean db for academic upgrade simply by recreating
        # In a real app we'd use migration tools
        # db.drop_all() # Uncomment to reset DB completely on restart
        db.create_all()
    app.run(debug=True)
