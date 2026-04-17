import os
from flask import Flask, render_template, request, redirect, url_for, flash, send_file, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from cryptography.fernet import Fernet
import base64
import hashlib
from io import BytesIO
from datetime import datetime
from dotenv import load_dotenv
import json

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'your-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///secure_files.db'
app.config['UPLOAD_FOLDER'] = 'encrypted_files'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Database Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    encryption_key = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    files = db.relationship('EncryptedFile', back_populates='owner', cascade='all, delete-orphan')
    shared_with = db.relationship('FileShare', back_populates='shared_to_user', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def generate_encryption_key(self):
        """Generate a unique encryption key for the user"""
        self.encryption_key = base64.urlsafe_b64encode(
            Fernet.generate_key()
        ).decode()

    def get_cipher_suite(self):
        """Get the cipher suite for encrypting/decrypting files"""
        key = base64.urlsafe_b64decode(self.encryption_key)
        return Fernet(key)

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return True

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)


class EncryptedFile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    owner = db.relationship('User', back_populates='files')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_public = db.Column(db.Boolean, default=False)
    shares = db.relationship('FileShare', back_populates='file', cascade='all, delete-orphan')


class FileShare(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    file_id = db.Column(db.Integer, db.ForeignKey('encrypted_file.id'), nullable=False)
    file = db.relationship('EncryptedFile', back_populates='shares')
    shared_to_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    shared_to_user = db.relationship('User', back_populates='shared_with')
    access_level = db.Column(db.String(20), default='view')  # view, download, delete
    shared_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Encryption/Decryption Functions
def encrypt_file(file_data, cipher_suite):
    """Encrypt file data"""
    return cipher_suite.encrypt(file_data)


def decrypt_file(encrypted_data, cipher_suite):
    """Decrypt file data"""
    return cipher_suite.decrypt(encrypted_data)


# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not username or not email or not password:
            flash('All fields are required', 'error')
            return redirect(url_for('register'))

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return redirect(url_for('register'))

        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return redirect(url_for('register'))

        if User.query.filter_by(email=email).first():
            flash('Email already exists', 'error')
            return redirect(url_for('register'))

        user = User(username=username, email=email)
        user.set_password(password)
        user.generate_encryption_key()

        db.session.add(user)
        db.session.commit()

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out', 'success')
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    # Get user's own files
    user_files = EncryptedFile.query.filter_by(owner_id=current_user.id).all()

    # Get files shared with user
    shared_files = db.session.query(EncryptedFile).join(
        FileShare, FileShare.file_id == EncryptedFile.id
    ).filter(FileShare.shared_to_user_id == current_user.id).all()

    return render_template('dashboard.html', user_files=user_files, shared_files=shared_files)


@app.route('/upload', methods=['POST'])
@login_required
def upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No file selected'}), 400

    file = request.files['file']

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    try:
        # Read file data
        file_data = file.read()

        # Generate unique filename
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        secure_name = secure_filename(file.filename)
        encrypted_filename = f"{timestamp}_{secure_name}.enc"
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], encrypted_filename)

        # Encrypt file
        cipher_suite = current_user.get_cipher_suite()
        encrypted_data = encrypt_file(file_data, cipher_suite)

        # Save encrypted file
        with open(file_path, 'wb') as f:
            f.write(encrypted_data)

        # Save file metadata to database
        encrypted_file = EncryptedFile(
            filename=encrypted_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=len(file_data),
            owner_id=current_user.id
        )

        db.session.add(encrypted_file)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'File encrypted and uploaded successfully',
            'file_id': encrypted_file.id
        })

    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@app.route('/download/<int:file_id>')
@login_required
def download(file_id):
    encrypted_file = EncryptedFile.query.get(file_id)

    if not encrypted_file:
        flash('File not found', 'error')
        return redirect(url_for('dashboard'))

    # Check access permissions
    is_owner = encrypted_file.owner_id == current_user.id
    is_shared = FileShare.query.filter_by(
        file_id=file_id,
        shared_to_user_id=current_user.id
    ).first()

    if not is_owner and not is_shared:
        flash('You do not have permission to download this file', 'error')
        return redirect(url_for('dashboard'))

    try:
        # Read and decrypt file
        with open(encrypted_file.file_path, 'rb') as f:
            encrypted_data = f.read()

        cipher_suite = encrypted_file.owner.get_cipher_suite()
        decrypted_data = decrypt_file(encrypted_data, cipher_suite)

        # Return decrypted file
        return send_file(
            BytesIO(decrypted_data),
            as_attachment=True,
            download_name=encrypted_file.original_filename
        )

    except Exception as e:
        flash(f'Download failed: {str(e)}', 'error')
        return redirect(url_for('dashboard'))


@app.route('/download-encrypted/<int:file_id>')
@login_required
def download_encrypted(file_id):
    """Download the encrypted file without decryption"""
    encrypted_file = EncryptedFile.query.get(file_id)

    if not encrypted_file:
        flash('File not found', 'error')
        return redirect(url_for('dashboard'))

    # Check access permissions - only owner can download encrypted file
    if encrypted_file.owner_id != current_user.id:
        flash('Only the file owner can download the encrypted file', 'error')
        return redirect(url_for('dashboard'))

    try:
        # Read encrypted file as-is
        with open(encrypted_file.file_path, 'rb') as f:
            encrypted_data = f.read()

        # Return encrypted file
        return send_file(
            BytesIO(encrypted_data),
            as_attachment=True,
            download_name=encrypted_file.filename
        )

    except Exception as e:
        flash(f'Download failed: {str(e)}', 'error')
        return redirect(url_for('dashboard'))


@app.route('/delete/<int:file_id>', methods=['POST'])
@login_required
def delete(file_id):
    encrypted_file = EncryptedFile.query.get(file_id)

    if not encrypted_file:
        return jsonify({'error': 'File not found'}), 404

    if encrypted_file.owner_id != current_user.id:
        return jsonify({'error': 'You do not have permission to delete this file'}), 403

    try:
        # Delete physical file
        if os.path.exists(encrypted_file.file_path):
            os.remove(encrypted_file.file_path)

        # Delete from database
        db.session.delete(encrypted_file)
        db.session.commit()

        return jsonify({'success': True, 'message': 'File deleted successfully'})

    except Exception as e:
        return jsonify({'error': f'Delete failed: {str(e)}'}), 500


@app.route('/share/<int:file_id>', methods=['POST'])
@login_required
def share(file_id):
    encrypted_file = EncryptedFile.query.get(file_id)

    if not encrypted_file or encrypted_file.owner_id != current_user.id:
        return jsonify({'error': 'File not found or you do not have permission'}), 403

    try:
        username = request.json.get('username')
        access_level = request.json.get('access_level', 'view')  # view, download, delete

        target_user = User.query.filter_by(username=username).first()

        if not target_user:
            return jsonify({'error': 'User not found'}), 404

        if target_user.id == current_user.id:
            return jsonify({'error': 'Cannot share with yourself'}), 400

        # Check if already shared
        existing = FileShare.query.filter_by(
            file_id=file_id,
            shared_to_user_id=target_user.id
        ).first()

        if existing:
            existing.access_level = access_level
        else:
            file_share = FileShare(
                file_id=file_id,
                shared_to_user_id=target_user.id,
                access_level=access_level
            )
            db.session.add(file_share)

        db.session.commit()

        return jsonify({'success': True, 'message': f'File shared with {username}'})

    except Exception as e:
        return jsonify({'error': f'Share failed: {str(e)}'}), 500


@app.route('/shares/<int:file_id>')
@login_required
def get_shares(file_id):
    encrypted_file = EncryptedFile.query.get(file_id)

    if not encrypted_file or encrypted_file.owner_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403

    shares = FileShare.query.filter_by(file_id=file_id).all()
    share_data = [
        {
            'id': share.id,
            'username': share.shared_to_user.username,
            'access_level': share.access_level
        }
        for share in shares
    ]

    return jsonify(share_data)


@app.route('/unshare/<int:share_id>', methods=['POST'])
@login_required
def unshare(share_id):
    file_share = FileShare.query.get(share_id)

    if not file_share:
        return jsonify({'error': 'Share not found'}), 404

    encrypted_file = file_share.file

    if encrypted_file.owner_id != current_user.id:
        return jsonify({'error': 'Unauthorized'}), 403

    try:
        db.session.delete(file_share)
        db.session.commit()

        return jsonify({'success': True, 'message': 'File unshared successfully'})

    except Exception as e:
        return jsonify({'error': f'Unshare failed: {str(e)}'}), 500


@app.route('/analytics')
@login_required
def analytics():
    """Analytics and statistics dashboard with graphs"""
    user_files = EncryptedFile.query.filter_by(owner_id=current_user.id).all()
    shared_files = db.session.query(EncryptedFile).join(
        FileShare, FileShare.file_id == EncryptedFile.id
    ).filter(FileShare.shared_to_user_id == current_user.id).all()

    # Calculate statistics
    total_files = len(user_files)
    total_size = sum(f.file_size for f in user_files)
    shared_count = len(shared_files)
    
    # File type distribution
    file_types = {}
    for file in user_files:
        ext = file.original_filename.rsplit('.', 1)[-1].lower() if '.' in file.original_filename else 'no_ext'
        file_types[ext] = file_types.get(ext, 0) + 1

    # Storage by month
    monthly_data = {}
    for file in user_files:
        month = file.created_at.strftime('%Y-%m')
        monthly_data[month] = monthly_data.get(month, 0) + file.file_size

    return render_template('analytics.html', 
                         total_files=total_files, 
                         total_size=total_size,
                         shared_count=shared_count,
                         file_types=json.dumps(file_types),
                         monthly_data=json.dumps(monthly_data))


@app.route('/api/analytics-data')
@login_required
def api_analytics_data():
    """API endpoint for analytics data"""
    user_files = EncryptedFile.query.filter_by(owner_id=current_user.id).all()
    
    # File size distribution
    size_ranges = {
        '< 1 MB': 0,
        '1-5 MB': 0,
        '5-10 MB': 0,
        '10-50 MB': 0,
        '50+ MB': 0
    }
    
    for file in user_files:
        size_mb = file.file_size / (1024 * 1024)
        if size_mb < 1:
            size_ranges['< 1 MB'] += 1
        elif size_mb < 5:
            size_ranges['1-5 MB'] += 1
        elif size_mb < 10:
            size_ranges['5-10 MB'] += 1
        elif size_mb < 50:
            size_ranges['10-50 MB'] += 1
        else:
            size_ranges['50+ MB'] += 1
    
    # Upload frequency (last 7 days)
    from datetime import timedelta
    last_7_days = {}
    for i in range(7):
        date = (datetime.utcnow() - timedelta(days=i)).strftime('%Y-%m-%d')
        last_7_days[date] = 0
    
    for file in user_files:
        date = file.created_at.strftime('%Y-%m-%d')
        if date in last_7_days:
            last_7_days[date] += 1
    
    return jsonify({
        'size_ranges': size_ranges,
        'upload_frequency': dict(reversed(list(last_7_days.items())))
    })


@app.route('/profile')
@login_required
def profile():
    """User profile and settings page"""
    user_files = EncryptedFile.query.filter_by(owner_id=current_user.id).count()
    shared_files = db.session.query(FileShare).filter_by(shared_to_user_id=current_user.id).count()
    account_age = (datetime.utcnow() - current_user.created_at).days
    
    return render_template('profile.html',
                         user_files=user_files,
                         shared_files=shared_files,
                         account_age=account_age)


@app.route('/activity')
@login_required
def activity():
    """Activity log and recent actions"""
    user_files = EncryptedFile.query.filter_by(owner_id=current_user.id).order_by(
        EncryptedFile.created_at.desc()
    ).limit(50).all()
    
    shared_activity = FileShare.query.filter_by(shared_to_user_id=current_user.id).order_by(
        FileShare.shared_at.desc()
    ).limit(50).all()
    
    return render_template('activity.html',
                         user_files=user_files,
                         shared_activity=shared_activity)


@app.route('/files')
@login_required
def files():
    """File browser/explorer view"""
    user_files = EncryptedFile.query.filter_by(owner_id=current_user.id).order_by(
        EncryptedFile.created_at.desc()
    ).all()
    
    shared_files = db.session.query(EncryptedFile).join(
        FileShare, FileShare.file_id == EncryptedFile.id
    ).filter(FileShare.shared_to_user_id == current_user.id).all()
    
    return render_template('files.html',
                         user_files=user_files,
                         shared_files=shared_files)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)
