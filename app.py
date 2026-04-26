import os
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_socketio import SocketIO
from werkzeug.utils import secure_filename

from config import Config
from models import db, User, Job, Connection, Resume, Post, Comment, Message, Company, LoginHistory, SystemLog, JobApplication
from resume_parser import extract_text_from_pdf, extract_skills
from ai_engine import recommend_jobs, calculate_skill_gaps, predict_career_path, analyze_profile_quality, recommend_connections, get_industry_trends
from feed_algorithm import get_feed_posts
from messaging import init_socket_events

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
socketio = SocketIO(app, cors_allowed_origins="*")
init_socket_events(socketio)

login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['UPLOAD_FOLDER_STATIC'], exist_ok=True)

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────
def log_event(event_type, description, user_id=None):
    log = SystemLog(event_type=event_type, description=description, user_id=user_id)
    db.session.add(log)
    db.session.commit()

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ─────────────────────────────────────────────
# PORTAL / AUTH ROUTES
# ─────────────────────────────────────────────
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('feed'))
    return render_template('welcome.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(user)
            log_event('USER_LOGIN', f'User {user.name} logged in', user.id)
            
            # Record Login History
            login_event = LoginHistory(
                user_id=user.id,
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            db.session.add(login_event)
            db.session.commit()
            
            return redirect(url_for('feed'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()

        if user and user.check_password(password) and user.is_admin:
            login_user(user)
            log_event('ADMIN_LOGIN', f'Admin {user.name} accessed console', user.id)
            
            # Record Login History
            login_event = LoginHistory(
                user_id=user.id,
                ip_address=request.remote_addr,
                user_agent=request.user_agent.string
            )
            db.session.add(login_event)
            db.session.commit()
            
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid admin credentials or access denied.', 'danger')
            log_event('FAILED_ADMIN_LOGIN', f'Failed admin login attempt for {email}')

    return render_template('admin_login.html')

@app.route('/login-history')
@login_required
def login_history():
    history = LoginHistory.query.filter_by(user_id=current_user.id).order_by(LoginHistory.timestamp.desc()).all()
    return render_template('login_history.html', history=history)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')

        if User.query.filter_by(email=email).first():
            flash('Email already registered', 'warning')
            return redirect(url_for('register'))

        new_user = User(name=name, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        
        log_event('USER_REGISTER', f'New user registered: {name}', new_user.id)
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    log_event('USER_LOGOUT', f'User {current_user.name} logged out', current_user.id)
    logout_user()
    return redirect(url_for('index'))

# ─────────────────────────────────────────────
# FEED ROUTES
# ─────────────────────────────────────────────
@app.route('/feed')
@login_required
def feed():
    all_posts = Post.query.all()
    ranked_posts = get_feed_posts(current_user, all_posts)

    all_jobs = Job.query.all()
    all_users = User.query.all()
    smart_connections = recommend_connections(current_user, all_users, top_n=3)
    trending_skills = get_industry_trends(all_jobs)

    return render_template('feed.html', posts=ranked_posts, smart_connections=smart_connections, trending_skills=trending_skills)

@app.route('/api/post', methods=['POST'])
@login_required
def create_post():
    content = request.form.get('content')
    if not content:
        flash("Post content cannot be empty", "danger")
        return redirect(url_for('feed'))

    image_filename = ""
    if 'image' in request.files:
        file = request.files['image']
        if file and file.filename != '':
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER_STATIC'], filename)
            file.save(filepath)
            image_filename = filename

    new_post = Post(user_id=current_user.id, content=content, image=image_filename)
    db.session.add(new_post)
    db.session.commit()
    
    log_event('POST_CREATED', f'User {current_user.name} created post {new_post.id}', current_user.id)
    flash("Post created successfully", "success")
    return redirect(url_for('feed'))

@app.route('/api/like/<int:post_id>', methods=['POST'])
@login_required
def like_post(post_id):
    post = Post.query.get_or_404(post_id)
    post.likes_count += 1
    db.session.commit()
    log_event('POST_LIKED', f'User {current_user.name} liked post {post_id}', current_user.id)
    return jsonify({'likes': post.likes_count, 'status': 'ok'})

@app.route('/api/comment/<int:post_id>', methods=['POST'])
@login_required
def add_comment(post_id):
    post = Post.query.get_or_404(post_id)
    content = request.form.get('content', '').strip()
    if not content:
        return jsonify({'error': 'Comment cannot be empty'}), 400

    comment = Comment(post_id=post.id, user_id=current_user.id, content=content)
    db.session.add(comment)
    db.session.commit()
    
    log_event('COMMENT_ADDED', f'User {current_user.name} commented on post {post_id}', current_user.id)
    return jsonify({
        'status': 'ok',
        'comment': {
            'author': current_user.name,
            'content': comment.content,
            'timestamp': comment.timestamp.strftime('%b %d, %Y %I:%M %p')
        }
    })

@app.route('/api/comments/<int:post_id>')
@login_required
def get_comments(post_id):
    comments = Comment.query.filter_by(post_id=post_id).order_by(Comment.timestamp.asc()).all()
    return jsonify([{
        'author': c.author.name,
        'content': c.content,
        'timestamp': c.timestamp.strftime('%b %d, %Y %I:%M %p')
    } for c in comments])

# ─────────────────────────────────────────────
# DASHBOARD / PROFILE ROUTES
# ─────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    all_jobs = Job.query.all()
    recommendations = recommend_jobs(current_user.skills, all_jobs, top_n=5)

    for rec in recommendations:
        rec['gaps'] = calculate_skill_gaps(current_user.skills, rec['job'].required_skills)

    career_paths = predict_career_path(current_user.skills, all_jobs)
    profile_quality = analyze_profile_quality(current_user)

    connections_count = Connection.query.filter(
        ((Connection.user_id == current_user.id) | (Connection.connected_user_id == current_user.id)) &
        (Connection.status == 'accepted')
    ).count()

    # Fetch User's applications
    user_applications = JobApplication.query.filter_by(user_id=current_user.id).order_by(JobApplication.timestamp.desc()).all()

    return render_template('dashboard.html',
                           user=current_user,
                           recommendations=recommendations,
                           career_paths=career_paths,
                           profile_quality=profile_quality,
                           connections_count=connections_count,
                           applications=user_applications)

# ─────────────────────────────────────────────
# JOB APPLICATION ROUTES
# ─────────────────────────────────────────────
@app.route('/apply/<int:job_id>', methods=['GET', 'POST'])
@login_required
def apply_job(job_id):
    job = Job.query.get_or_404(job_id)
    
    # Check if already applied
    existing = JobApplication.query.filter_by(user_id=current_user.id, job_id=job_id).first()
    if existing:
        flash("You have already applied for this position.", "info")
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        cover_letter = request.form.get('cover_letter')
        new_app = JobApplication(user_id=current_user.id, job_id=job.id, cover_letter=cover_letter)
        db.session.add(new_app)
        db.session.commit()
        
        log_event('JOB_APPLIED', f'User {current_user.name} applied for {job.title}', current_user.id)
        flash("Application submitted successfully!", "success")
        return redirect(url_for('dashboard'))
        
    return render_template('job_application_form.html', job=job)

@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        current_user.bio = request.form.get('bio', '')
        current_user.skills = request.form.get('skills', '')
        current_user.experience = request.form.get('experience', '')
        current_user.education = request.form.get('education', '')
        current_user.certifications = request.form.get('certifications', '')

        if 'profile_photo' in request.files:
            file = request.files['profile_photo']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER_STATIC'], filename))
                current_user.profile_photo = filename

        if 'banner_image' in request.files:
            file = request.files['banner_image']
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER_STATIC'], filename))
                current_user.banner_image = filename

        db.session.commit()
        log_event('PROFILE_UPDATED', f'User {current_user.name} updated profile', current_user.id)
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('profile'))

    profile_quality = analyze_profile_quality(current_user)
    return render_template('profile.html', user=current_user, profile_quality=profile_quality)

@app.route('/upload_resume', methods=['POST'])
@login_required
def upload_resume():
    if 'resume' not in request.files:
        flash('No file uploaded', 'danger')
        return redirect(url_for('profile'))

    file = request.files['resume']
    if file and file.filename.endswith('.pdf'):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        new_resume = Resume(user_id=current_user.id, file_path=filepath)
        db.session.add(new_resume)

        text = extract_text_from_pdf(filepath)
        found_skills = extract_skills(text)

        if found_skills:
            existing_skills = [s.strip().lower() for s in current_user.skills.split(',') if s.strip()]
            new_skills = set(existing_skills + found_skills)
            current_user.skills = ', '.join(new_skills).title()

        db.session.commit()
        log_event('RESUME_UPLOADED', f'User {current_user.name} uploaded resume', current_user.id)
        flash(f'Resume processed! Extracted skills: {", ".join(found_skills).title()}', 'success')
    else:
        flash('Only PDF files are allowed', 'warning')

    return redirect(url_for('profile'))

# ─────────────────────────────────────────────
# NETWORK / COMPANY ROUTES
# ─────────────────────────────────────────────
@app.route('/network')
@login_required
def network():
    users = User.query.filter(User.id != current_user.id).limit(20).all()
    accepted_connections = Connection.query.filter(
        ((Connection.user_id == current_user.id) | (Connection.connected_user_id == current_user.id)) &
        (Connection.status == 'accepted')
    ).all()

    connected_ids = [c.connected_user_id if c.user_id == current_user.id else c.user_id for c in accepted_connections]
    smart_connections = recommend_connections(current_user, users, top_n=5)

    return render_template('network.html', users=users, connected_ids=connected_ids, smart_connections=smart_connections)

@app.route('/connect/<int:user_id>', methods=['POST'])
@login_required
def connect_user(user_id):
    if user_id != current_user.id:
        existing = Connection.query.filter_by(user_id=current_user.id, connected_user_id=user_id).first()
        if not existing:
            new_conn = Connection(user_id=current_user.id, connected_user_id=user_id, status='accepted')
            db.session.add(new_conn)
            db.session.commit()
            log_event('CONNECTION_ESTABLISHED', f'User {current_user.id} connected with {user_id}', current_user.id)
            flash('Connection successfully established!', 'success')
    return redirect(url_for('network'))

@app.route('/companies')
@login_required
def companies():
    all_companies = Company.query.all()
    return render_template('company.html', companies=all_companies)

# ─────────────────────────────────────────────
# ADMIN ROUTES
# ─────────────────────────────────────────────
@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    total_users = User.query.count()
    total_posts = Post.query.count()
    total_companies = Company.query.count()
    total_comments = Comment.query.count()
    all_users = User.query.order_by(User.id.asc()).all()
    recent_logins = LoginHistory.query.order_by(LoginHistory.timestamp.desc()).limit(50).all()
    all_posts = Post.query.order_by(Post.timestamp.desc()).limit(20).all()
    all_companies = Company.query.all()
    system_logs = SystemLog.query.order_by(SystemLog.timestamp.desc()).limit(50).all()
    
    # Fetch all job applications for review
    all_applications = JobApplication.query.order_by(JobApplication.timestamp.desc()).all()

    return render_template('admin_dashboard.html',
                           total_users=total_users,
                           total_posts=total_posts,
                           total_companies=total_companies,
                           total_comments=total_comments,
                           all_users=all_users,
                           recent_logins=recent_logins,
                           all_posts=all_posts,
                           all_companies=all_companies,
                           system_logs=system_logs,
                           all_applications=all_applications)

@app.route('/admin/application/<int:app_id>/<string:action>', methods=['POST'])
@login_required
@admin_required
def admin_review_application(app_id, action):
    application = JobApplication.query.get_or_404(app_id)
    notes = request.form.get('notes', '')
    
    if action == 'accept':
        application.status = 'accepted'
    elif action == 'decline':
        application.status = 'declined'
    
    application.admin_notes = notes
    db.session.commit()
    
    log_event('ADMIN_APP_REVIEW', f'Admin {current_user.name} {action}ed application {app_id}', current_user.id)
    flash(f"Application for {application.user.name} has been {action}ed.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_user(user_id):
    if user_id == current_user.id:
        flash("You cannot delete your own admin account.", "warning")
        return redirect(url_for('admin_dashboard'))
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    log_event('ADMIN_DELETE_USER', f'Admin deleted user {user.name}', current_user.id)
    flash(f"User '{user.name}' has been deleted.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_post/<int:post_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    log_event('ADMIN_DELETE_POST', f'Admin deleted post {post_id}', current_user.id)
    flash("Post deleted successfully.", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/toggle_admin/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def admin_toggle_admin(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("Cannot change your own admin status.", "warning")
        return redirect(url_for('admin_dashboard'))
    user.is_admin = not user.is_admin
    db.session.commit()
    status = "promoted to Admin" if user.is_admin else "revoked Admin access"
    log_event('ADMIN_STATUS_CHANGE', f'Admin {current_user.name} changed status of {user.name} to {user.is_admin}', current_user.id)
    flash(f"User '{user.name}' has been {status}.", "info")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/add_company', methods=['POST'])
@login_required
@admin_required
def admin_add_company():
    name = request.form.get('name')
    industry = request.form.get('industry')
    description = request.form.get('description')
    
    new_company = Company(name=name, industry=industry, description=description)
    db.session.add(new_company)
    db.session.commit()
    
    log_event('ADMIN_ADD_COMPANY', f'Admin added company {name}', current_user.id)
    flash(f"Company {name} registered!", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/add_job', methods=['POST'])
@login_required
@admin_required
def admin_add_job():
    company_id = request.form.get('company_id')
    title = request.form.get('title')
    description = request.form.get('description')
    skills = request.form.get('skills')
    
    new_job = Job(company_id=company_id, title=title, description=description, required_skills=skills)
    db.session.add(new_job)
    db.session.commit()
    
    log_event('ADMIN_ADD_JOB', f'Admin added job {title} to company {company_id}', current_user.id)
    flash(f"Job {title} posted!", "success")
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/user_login_history/<int:user_id>')
@login_required
@admin_required
def admin_user_login_history(user_id):
    user = User.query.get_or_404(user_id)
    history = LoginHistory.query.filter_by(user_id=user_id).order_by(LoginHistory.timestamp.desc()).all()
    return render_template('login_history.html', history=history, viewed_user=user)

# ─────────────────────────────────────────────
# 403 ERROR HANDLER
# ─────────────────────────────────────────────
@app.errorhandler(403)
def forbidden(e):
    return render_template('403.html'), 403

# ─────────────────────────────────────────────
# DB SEED
# ─────────────────────────────────────────────
def seed_db():
    if not User.query.filter_by(email='admin@careersphere.local').first():
        admin = User(name='Administrator', email='admin@careersphere.local', is_admin=True)
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print("Admin account created: admin@careersphere.local / admin123")

    if Company.query.count() == 0:
        print("Seeding initial AI mocked companies and jobs...")
        tech_corp = Company(name="TechCorp AI", description="Leading AI innovations.", industry="Technology")
        data_sys = Company(name="DataSys Inc", description="Big Data Solutions.", industry="Data Science")
        db.session.add(tech_corp)
        db.session.add(data_sys)
        db.session.commit()

        sample_jobs = [
            Job(company_id=tech_corp.id, title="Backend Engineer", description="Develop scalable backend systems for cloud platforms.", required_skills="Python, Sql, Django, Rest Api"),
            Job(company_id=data_sys.id, title="Data Scientist", description="Analyze complex datasets to deliver business insights.", required_skills="Python, Machine Learning, Data Science, Pandas, Sql"),
            Job(company_id=tech_corp.id, title="Frontend Developer", description="Build interactive, responsive UIs.", required_skills="Javascript, React, Html, Css"),
            Job(company_id=tech_corp.id, title="AI Researcher", description="Research next-gen language models.", required_skills="Python, Artificial Intelligence, Machine Learning, Numpy, Nlp, Deep Learning"),
        ]

        sample_conn_user = User(name="Alex Mercer", email="alex@careersphere.local")
        sample_conn_user.set_password('password')
        sample_conn_user.skills = "Javascript, React, Node.js, Sql"
        sample_conn_user.bio = "Creative Frontend Dev transitioning to Fullstack."
        db.session.add(sample_conn_user)

        sample_conn_user_2 = User(name="Dr. Ava Smith", email="ava@careersphere.local")
        sample_conn_user_2.set_password('password')
        sample_conn_user_2.skills = "Python, Machine Learning, Tensorflow, Pandas, Data Science"
        db.session.add(sample_conn_user_2)

        for j in sample_jobs:
            db.session.add(j)

        db.session.commit()

        sample_post = Post(user_id=sample_conn_user_2.id, content="Just published a new paper on NLP optimizations! #AI #Research")
        db.session.add(sample_post)
        db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_db()
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)
