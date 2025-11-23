const API_BASE_URL = 'http://localhost:5000';

// DOM Elements
const fileInput = document.getElementById('fileInput');
const uploadArea = document.getElementById('uploadArea');
const fileInfo = document.getElementById('fileInfo');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const removeBtn = document.getElementById('removeBtn');
const uploadBtn = document.getElementById('uploadBtn');
const uploadBtnText = document.getElementById('uploadBtnText');
const progressContainer = document.getElementById('progressContainer');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');
const statusMessage = document.getElementById('statusMessage');
const downloadSection = document.getElementById('downloadSection');
const downloadUrlInput = document.getElementById('downloadUrl');
const copyBtn = document.getElementById('copyBtn');
const downloadLink = document.getElementById('downloadLink');

let selectedFile = null;

// Click to select file
uploadArea.addEventListener('click', () => {
    fileInput.click();
});

// File input change
fileInput.addEventListener('change', (e) => {
    handleFileSelect(e.target.files[0]);
});

// Drag and drop
uploadArea.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadArea.classList.add('dragover');
});

uploadArea.addEventListener('dragleave', () => {
    uploadArea.classList.remove('dragover');
});

uploadArea.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file) {
        handleFileSelect(file);
    }
});

// Handle file selection
function handleFileSelect(file) {
    if (!file) return;
    
    selectedFile = file;
    fileName.textContent = file.name;
    fileSize.textContent = formatFileSize(file.size);
    fileInfo.style.display = 'flex';
    uploadBtn.disabled = false;
    clearStatus();
}

// Remove file
removeBtn.addEventListener('click', () => {
    selectedFile = null;
    fileInput.value = '';
    fileInfo.style.display = 'none';
    uploadBtn.disabled = true;
    progressContainer.style.display = 'none';
    downloadSection.style.display = 'none';
    clearStatus();
});

// Upload button click
uploadBtn.addEventListener('click', async () => {
    if (!selectedFile) return;
    
    try {
        await uploadFile(selectedFile);
    } catch (error) {
        showStatus('error', `Upload failed: ${error.message}`);
        resetUploadUI();
    }
});

// Upload file function
async function uploadFile(file) {
    // Step 1: Get presigned URL from backend
    showStatus('info', 'Requesting upload URL...');
    uploadBtn.disabled = true;
    uploadBtnText.textContent = 'Preparing...';
    
    const presignedUrlResponse = await fetch(`${API_BASE_URL}/api/get-upload-url`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            filename: file.name,
            contentType: file.type || 'application/octet-stream'
        })
    });
    
    if (!presignedUrlResponse.ok) {
        const error = await presignedUrlResponse.json();
        throw new Error(error.error || 'Failed to get upload URL');
    }
    
    const { uploadUrl, s3Key, contentType } = await presignedUrlResponse.json();
    
    // Step 2: Upload file directly to S3
    showStatus('info', 'Uploading to S3...');
    uploadBtnText.textContent = 'Uploading...';
    progressContainer.style.display = 'block';
    progressFill.style.width = '0%';
    progressText.textContent = '0%';
    
    const xhr = new XMLHttpRequest();
    
    return new Promise((resolve, reject) => {
        // Track upload progress
        xhr.upload.addEventListener('progress', (e) => {
            if (e.lengthComputable) {
                const percentComplete = (e.loaded / e.total) * 100;
                progressFill.style.width = `${percentComplete}%`;
                progressText.textContent = `${Math.round(percentComplete)}%`;
            }
        });
        
        // Handle completion
        xhr.addEventListener('load', async () => {
            if (xhr.status === 200 || xhr.status === 204) {
                showStatus('success', 'File uploaded successfully! Generating download link...');
                uploadBtnText.textContent = 'Upload Complete ✓';
                
                // Step 3: Generate download URL
                try {
                    await generateDownloadUrl(s3Key);
                } catch (error) {
                    console.error('Failed to generate download URL:', error);
                    showStatus('error', `Upload successful but failed to generate download URL: ${error.message}`);
                }
                
                resolve();
            } else {
                // Try to get error message from response
                let errorMsg = `Upload failed with status ${xhr.status}`;
                try {
                    const errorText = xhr.responseText || xhr.response;
                    if (errorText) {
                        errorMsg += `: ${errorText}`;
                    }
                } catch (e) {
                    // Ignore parsing errors
                }
                console.error('S3 Upload Error:', {
                    status: xhr.status,
                    statusText: xhr.statusText,
                    response: xhr.responseText,
                    responseHeaders: xhr.getAllResponseHeaders(),
                    uploadUrl: uploadUrl.substring(0, 100) + '...' // Log partial URL for debugging
                });
                reject(new Error(errorMsg));
            }
        });
        
        // Handle errors
        xhr.addEventListener('error', () => {
            reject(new Error('Network error during upload'));
        });
        
        xhr.addEventListener('abort', () => {
            reject(new Error('Upload aborted'));
        });
        
        // Start upload
        xhr.open('PUT', uploadUrl);
        // CRITICAL: Must match the exact Content-Type used in presigned URL generation
        // If Content-Type doesn't match, S3 will return 403 Forbidden
        xhr.setRequestHeader('Content-Type', contentType || file.type || 'application/octet-stream');
        xhr.send(file);
    });
}

// Utility functions
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

function showStatus(type, message) {
    statusMessage.textContent = message;
    statusMessage.className = `status-message ${type}`;
}

function clearStatus() {
    statusMessage.textContent = '';
    statusMessage.className = 'status-message';
}

// Generate download URL after successful upload
async function generateDownloadUrl(s3Key) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/get-download-url`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                s3Key: s3Key,
                expiresIn: 300  // 5 minutes
            })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to generate download URL');
        }
        
        const { downloadUrl, expiresIn } = await response.json();
        
        // Display download URL
        downloadUrlInput.value = downloadUrl;
        downloadLink.href = downloadUrl;
        downloadSection.style.display = 'block';
        
        showStatus('success', `File uploaded! Download link generated (valid for 5 minutes)`);
        
    } catch (error) {
        console.error('Error generating download URL:', error);
        throw error;
    }
}

// Copy download URL to clipboard
copyBtn.addEventListener('click', async () => {
    try {
        await navigator.clipboard.writeText(downloadUrlInput.value);
        copyBtn.textContent = '✓ Copied!';
        copyBtn.classList.add('copied');
        setTimeout(() => {
            copyBtn.textContent = '📋 Copy';
            copyBtn.classList.remove('copied');
        }, 2000);
    } catch (error) {
        // Fallback for older browsers
        downloadUrlInput.select();
        document.execCommand('copy');
        copyBtn.textContent = '✓ Copied!';
        copyBtn.classList.add('copied');
        setTimeout(() => {
            copyBtn.textContent = '📋 Copy';
            copyBtn.classList.remove('copied');
        }, 2000);
    }
});

function resetUploadUI() {
    uploadBtn.disabled = false;
    uploadBtnText.textContent = 'Upload File';
    progressContainer.style.display = 'none';
    progressFill.style.width = '0%';
    progressText.textContent = '0%';
    downloadSection.style.display = 'none';
    downloadUrlInput.value = '';
}

