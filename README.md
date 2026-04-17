# 🔒 Secure File Encryption and Access Control System

A web-based application for securely encrypting, storing, and sharing files with granular access control. Built with Python Flask backend and modern HTML/CSS/JavaScript frontend.

## Features

✨ **Core Features:**
- **User Authentication**: Secure registration and login system
- **File Encryption**: Military-grade encryption using Fernet (AES-128)
- **File Management**: Upload, download, and delete encrypted files
- **Access Control**: Share files with different permission levels (view, download)
- **User-Specific Keys**: Each user has their own unique encryption key
- **Responsive Design**: Works seamlessly on desktop and mobile devices

## System Architecture

```
┌─────────────────────────────────────────────────────┐
│           Web Browser (Frontend)                     │
│   HTML/CSS/JavaScript - Responsive UI               │
└────────────────────┬────────────────────────────────┘
                     │ HTTP/HTTPS
┌────────────────────▼────────────────────────────────┐
│         Flask Application (Backend)                  │
│  - User Management & Authentication                 │
│  - File Encryption/Decryption                       │
│  - Access Control & Permissions                     │
│  - API Endpoints                                    │
└────────────────────┬────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
┌───────▼──────────┐    ┌────────▼─────────┐
│  SQLite Database │    │ Encrypted Files  │
│  - Users         │    │ Storage          │
│  - File Metadata │    │ /encrypted_files │
│  - Permissions   │    │                  │
└──────────────────┘    └──────────────────┘
```

## Security Features

🔐 **Encryption & Security:**
- **Fernet Encryption**: Symmetric key encryption with AES-128
- **User-Specific Keys**: Each user has a unique encryption key
- **Password Hashing**: Bcrypt password hashing with salt
- **Session Management**: Flask-Login with secure sessions
- **CSRF Protection**: Cross-Site Request Forgery protection
- **File Size Limits**: Maximum 100MB per file (configurable)

## Project Structure

```
secure-file-encryption/
│
├── app.py                          # Main Flask application
├── requirements.txt                # Python dependencies
├── .env                           # Configuration file
├── README.md                      # This file
│
├── templates/                     # HTML Templates
│   ├── base.html                 # Base template with navbar
│   ├── login.html                # Login page
│   ├── register.html             # Registration page
│   └── dashboard.html            # Main dashboard
│
├── static/                        # Static files
│   ├── style.css                 # Styling
│   └── script.js                 # Client-side JavaScript
│
└── encrypted_files/              # Directory for stored encrypted files
```

## Installation & Setup

### Prerequisites
- Python 3.7+
- pip (Python package manager)
- Modern web browser

### Step 1: Clone or Download the Project
```bash
cd /path/to/Secure-File-Encryption-and-Access-Control-System
```

### Step 2: Create a Virtual Environment
```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure the Application
Edit `.env` file and update:
```
SECRET_KEY=your-own-secret-key-here
DEBUG=True  (for development only)
```

### Step 5: Run the Application
```bash
python app.py
```

The application will be available at: `http://localhost:5000`

## Usage Guide

### 1. Register a New Account
- Navigate to the login page
- Click "Register here" link
- Fill in username, email, and password
- Click "Register" button
- You'll be able to login with your credentials

### 2. Login
- Enter your username and password
- Click "Login" button
- You'll be redirected to your dashboard

### 3. Upload and Encrypt Files
- Click "Upload & Encrypt Files" button
- Select one or multiple files from your computer
- Files will be encrypted with your unique encryption key
- Wait for upload to complete

### 4. View Your Files
- All your uploaded files appear in "My Encrypted Files"
- Shows filename, size, and upload date
- Download, Share, or Delete options available

### 5. Share Files with Others
- Click "Share" button on any file
- Enter the username of the person to share with
- Select access level (View Only or Download)
- The file will appear in their "Files Shared With Me" section

### 6. Download Files
- Click "Download" button to get the decrypted file
- File is downloaded in its original format
- Only accessible users can download

### 7. Manage Shared Access
- Click "Share" to see who has access
- Remove specific users by clicking "Remove"

## Database Models

### User Model
```python
- id: Primary Key
- username: Unique username
- email: Unique email address
- password_hash: Hashed password
- encryption_key: User's unique encryption key
- created_at: Account creation timestamp
```

### EncryptedFile Model
```python
- id: Primary Key
- filename: Encrypted filename
- original_filename: Original filename
- file_path: Path to encrypted file
- file_size: File size in bytes
- owner_id: Foreign key to User
- created_at: Upload timestamp
- is_public: Public access flag
```

### FileShare Model
```python
- id: Primary Key
- file_id: Foreign key to EncryptedFile
- shared_to_user_id: Foreign key to User
- access_level: Permission level (view/download)
- shared_at: Share timestamp
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Redirect to dashboard or login |
| GET | `/register` | Registration page |
| POST | `/register` | Create new user account |
| GET | `/login` | Login page |
| POST | `/login` | Authenticate user |
| GET | `/logout` | Logout user |
| GET | `/dashboard` | Main dashboard |
| POST | `/upload` | Upload and encrypt file |
| GET | `/download/<id>` | Download and decrypt file |
| POST | `/delete/<id>` | Delete file |
| POST | `/share/<id>` | Share file with user |
| GET | `/shares/<id>` | Get share information |
| POST | `/unshare/<id>` | Remove share access |

## Encryption Process

### Uploading a File:
1. User selects file from computer
2. File is read into memory
3. File is encrypted using user's Fernet key (AES-128)
4. Encrypted bytes are saved to disk
5. File metadata is saved to database

### Downloading a File:
1. User requests file download
2. Access control checks are performed
3. Encrypted file is read from disk
4. File is decrypted using owner's encryption key
5. Original file is sent to user's browser

## Security Best Practices

✅ **Implemented:**
- Unique encryption key per user
- Password hashing with salt
- Session-based authentication
- File ownership verification
- Access control checks
- CSRF protection
- Secure file storage

⚠️ **For Production Deployment:**
1. Change `SECRET_KEY` to a strong random value
2. Set `DEBUG=False`
3. Use HTTPS/SSL encryption
4. Use PostgreSQL instead of SQLite
5. Implement rate limiting
6. Add two-factor authentication
7. Regular security audits
8. Backup encrypted files regularly
9. Use environment variables for sensitive data
10. Implement logging and monitoring

## Troubleshooting

### Port Already in Use
```bash
# If port 5000 is already in use, modify app.py:
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)  # Change port
```

### Database Issues
```bash
# Reset database (deletes all data):
rm secure_files.db
python app.py  # Will create new database
```

### Virtual Environment Issues
```bash
# Deactivate current environment
deactivate

# Create fresh environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
```

### Missing Files/Templates
- Ensure `templates/` and `static/` directories exist
- Check that all HTML files are in `templates/`
- Check that CSS and JS files are in `static/`

## Performance Considerations

- **File Size Limit**: Currently set to 100MB (configurable in `.env`)
- **Database**: SQLite is suitable for development; use PostgreSQL for production
- **Encryption**: Large files may take time to encrypt/decrypt
- **Storage**: Each file is stored encrypted on disk

## Future Enhancements

- 🔄 File versioning
- 📧 Email notifications for shared files
- 🗂️ Folder/directory support
- 👥 Group sharing
- 📊 Activity logs
- 🔑 Two-factor authentication
- 🌍 Multi-language support
- 🔍 Full-text search for files
- ⏰ Scheduled file deletion
- 🔗 Shareable links with expiration

## License

This project is provided as-is for educational purposes. Feel free to modify and use it according to your needs.

## Support & Contribution

For bugs, questions, or improvements, please create an issue or submit a pull request.

## Credits

Built with:
- **Flask**: Python web framework
- **SQLAlchemy**: Database ORM
- **Cryptography**: Encryption library
- **Flask-Login**: User session management
- **Bootstrap-inspired CSS**: Responsive design

---

**⚠️ Disclaimer**: This system provides encryption at the application level. For production use with sensitive data, consider additional security measures including:
- Network-level encryption (HTTPS/TLS)
- Hardware security modules
- Regular security audits
- Compliance with relevant regulations (GDPR, HIPAA, etc.)

Stay secure! 🔒
