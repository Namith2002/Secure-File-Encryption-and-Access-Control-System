// Toast notification system
function showToast(message, type = 'info', duration = 4000) {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    toast.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        padding: 1rem 1.5rem;
        border-radius: 8px;
        background: ${type === 'success' ? 'linear-gradient(135deg, #10b981 0%, #059669 100%)' : 
                     type === 'error' ? 'linear-gradient(135deg, #ef4444 0%, #dc2626 100%)' :
                     type === 'warning' ? 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)' :
                     'linear-gradient(135deg, #06b6d4 0%, #0891b2 100%)'},
        color: white;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.2);
        z-index: 2000;
        animation: slideInUp 0.3s ease-out;
        font-weight: 500;
        font-size: 0.95rem;
    `;
    
    const style = document.createElement('style');
    if (!document.querySelector('style[data-toast-style]')) {
        style.setAttribute('data-toast-style', 'true');
        style.textContent = `
            @keyframes slideInUp {
                from {
                    opacity: 0;
                    transform: translateY(20px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }
            @keyframes slideOutDown {
                from {
                    opacity: 1;
                    transform: translateY(0);
                }
                to {
                    opacity: 0;
                    transform: translateY(20px);
                }
            }
        `;
        document.head.appendChild(style);
    }
    
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.style.animation = 'slideOutDown 0.3s ease-out';
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

// Close alerts automatically after 5 seconds
document.addEventListener('DOMContentLoaded', function() {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.animation = 'slideDown 0.3s ease-out reverse';
            setTimeout(() => {
                alert.style.display = 'none';
            }, 300);
        }, 5000);
    });

    // Handle file input label text update with drag and drop
    const fileInput = document.getElementById('fileInput');
    const fileLabel = document.querySelector('.file-label');
    
    if (fileInput && fileLabel) {
        fileInput.addEventListener('change', function() {
            if (this.files.length > 0) {
                const totalSize = Array.from(this.files).reduce((sum, file) => sum + file.size, 0);
                fileLabel.textContent = `✓ ${this.files.length} file(s) selected (${formatFileSize(totalSize)})`;
            }
        });

        // Drag and drop support
        fileLabel.addEventListener('dragover', (e) => {
            e.preventDefault();
            fileLabel.style.borderColor = 'var(--primary-color)';
            fileLabel.style.background = 'linear-gradient(135deg, #e0e7ff 0%, #f0f9ff 100%)';
            fileLabel.style.transform = 'scale(1.02)';
        });

        fileLabel.addEventListener('dragleave', () => {
            fileLabel.style.borderColor = 'var(--gray-300)';
            fileLabel.style.background = 'linear-gradient(135deg, var(--gray-50) 0%, var(--gray-100) 100%)';
            fileLabel.style.transform = 'scale(1)';
        });

        fileLabel.addEventListener('drop', (e) => {
            e.preventDefault();
            fileLabel.style.borderColor = 'var(--gray-300)';
            fileLabel.style.background = 'linear-gradient(135deg, var(--gray-50) 0%, var(--gray-100) 100%)';
            fileLabel.style.transform = 'scale(1)';
            
            fileInput.files = e.dataTransfer.files;
            const event = new Event('change', { bubbles: true });
            fileInput.dispatchEvent(event);
        });
    }

    // Handle upload form
    const uploadForm = document.getElementById('uploadForm');
    if (uploadForm) {
        uploadForm.addEventListener('submit', handleFileUpload);
    }
});

// Format file size
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

// Copy to clipboard with feedback
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showToast('Copied to clipboard!', 'success', 2000);
    }).catch(() => {
        showToast('Failed to copy', 'error', 2000);
    });
}

// Enhanced file upload with progress
function handleFileUpload(e) {
    e.preventDefault();
    
    const fileInput = document.getElementById('fileInput');
    const uploadProgress = document.getElementById('uploadProgress');
    const uploadStatus = document.getElementById('uploadStatus');
    const progressFill = document.querySelector('.progress-fill');

    if (!fileInput.files.length) {
        showToast('Please select files to upload', 'warning');
        return;
    }

    // Validate file sizes (max 100MB per file)
    const maxSize = 100 * 1024 * 1024;
    for (let file of fileInput.files) {
        if (file.size > maxSize) {
            showToast(`File ${file.name} exceeds maximum size of 100MB`, 'error');
            return;
        }
    }

    uploadProgress.style.display = 'block';
    uploadStatus.innerHTML = '';
    let uploadedCount = 0;
    let errorCount = 0;

    Array.from(fileInput.files).forEach((file, index) => {
        const formData = new FormData();
        formData.append('file', file);

        fetch('/upload', {
            method: 'POST',
            body: formData
        })
        .then(response => {
            const progress = ((index + 1) / fileInput.files.length) * 100;
            progressFill.style.width = progress + '%';
            
            if (response.ok) {
                return response.json();
            } else {
                throw new Error(`Upload failed: ${response.statusText}`);
            }
        })
        .then(data => {
            uploadedCount++;
            if (uploadedCount + errorCount === fileInput.files.length) {
                uploadProgress.style.display = 'none';
                progressFill.style.width = '0%';
                
                if (errorCount === 0) {
                    uploadStatus.textContent = `✓ All ${uploadedCount} file(s) uploaded successfully!`;
                    uploadStatus.className = 'status-message success';
                    showToast(`${uploadedCount} file(s) encrypted successfully!`, 'success');
                    fileInput.value = '';
                    document.querySelector('.file-label').textContent = 'Choose Files to Encrypt';
                    setTimeout(() => {
                        location.reload();
                    }, 2000);
                } else {
                    uploadStatus.textContent = `✓ ${uploadedCount} uploaded, ✗ ${errorCount} failed`;
                    uploadStatus.className = 'status-message warning';
                }
            }
        })
        .catch(error => {
            errorCount++;
            console.error('Upload error:', error);
            if (uploadedCount + errorCount === fileInput.files.length) {
                uploadProgress.style.display = 'none';
                progressFill.style.width = '0%';
                uploadStatus.textContent = `Error: ${error.message}`;
                uploadStatus.className = 'status-message error';
                showToast(`Upload failed: ${error.message}`, 'error');
            }
        });
    });
}
