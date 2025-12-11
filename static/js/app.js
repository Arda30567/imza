let signaturePad;
let currentPDF = null;
let pdfCanvas = null;
let pdfPage = null;

// Initialize signature pad
document.addEventListener('DOMContentLoaded', function() {
    const canvas = document.getElementById('signature-canvas');
    if (canvas) {
        signaturePad = new SignaturePad(canvas, {
            backgroundColor: 'white',
            penColor: 'black',
            minWidth: 1,
            maxWidth: 3
        });
    }
    
    // Set today's date as default
    const dateInput = document.querySelector('input[name="date"]');
    if (dateInput) {
        const today = new Date().toISOString().split('T')[0];
        dateInput.value = today;
    }
    
    // Initialize event listeners
    initializeEventListeners();
});

function initializeEventListeners() {
    // PDF file input
    const pdfFileInput = document.getElementById('pdf-file');
    if (pdfFileInput) {
        pdfFileInput.addEventListener('change', handlePDFUpload);
    }
    
    // Signature method change
    const signatureMethods = document.querySelectorAll('input[name="signature-method"]');
    signatureMethods.forEach(method => {
        method.addEventListener('change', handleSignatureMethodChange);
    });
    
    // Signature photo upload
    const signaturePhotoInput = document.getElementById('signature-photo');
    if (signaturePhotoInput) {
        signaturePhotoInput.addEventListener('change', handleSignaturePhotoUpload);
    }
    
    // Report form
    const reportForm = document.getElementById('report-form');
    if (reportForm) {
        reportForm.addEventListener('submit', handleReportSubmit);
        reportForm.addEventListener('input', calculateTotal);
    }
}

// Tab switching
function showTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Remove active class from all buttons
    document.querySelectorAll('.tab-button').forEach(button => {
        button.classList.remove('active');
    });
    
    // Show selected tab
    document.getElementById(tabName).classList.add('active');
    
    // Add active class to clicked button
    event.target.classList.add('active');
}

// PDF Upload and Preview
async function handlePDFUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    if (file.type !== 'application/pdf') {
        showError('Lütfen sadece PDF dosyası yükleyin.');
        return;
    }
    
    if (file.size > 20 * 1024 * 1024) {
        showError('Dosya boyutu 20MB\'dan büyük olamaz.');
        return;
    }
    
    try {
        const arrayBuffer = await file.arrayBuffer();
        currentPDF = await pdfjsLib.getDocument({data: arrayBuffer}).promise;
        
        // Show first page preview
        await renderPDFPage(1);
        
        // Update page number input max value
        const pageInput = document.getElementById('page-number');
        if (pageInput) {
            pageInput.max = currentPDF.numPages;
        }
        
    } catch (error) {
        showError('PDF yüklenirken hata oluştu: ' + error.message);
    }
}

async function renderPDFPage(pageNum) {
    if (!currentPDF) return;
    
    try {
        pdfPage = await currentPDF.getPage(pageNum);
        const viewport = pdfPage.getViewport({ scale: 1.0 });
        
        // Create canvas for preview
        const previewContainer = document.getElementById('pdf-preview');
        previewContainer.innerHTML = '';
        
        pdfCanvas = document.createElement('canvas');
        const context = pdfCanvas.getContext('2d');
        
        // Set canvas size
        const scale = 0.8; // Scale down for preview
        pdfCanvas.width = viewport.width * scale;
        pdfCanvas.height = viewport.height * scale;
        
        previewContainer.appendChild(pdfCanvas);
        
        // Render PDF page
        const renderContext = {
            canvasContext: context,
            viewport: pdfPage.getViewport({ scale: scale })
        };
        
        await pdfPage.render(renderContext).promise;
        
        // Add click handler for signature placement
        pdfCanvas.addEventListener('click', handleCanvasClick);
        
    } catch (error) {
        showError('PDF sayfası render edilirken hata: ' + error.message);
    }
}

function handleCanvasClick(event) {
    const rect = pdfCanvas.getBoundingClientRect();
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;
    
    // Update coordinate inputs
    document.getElementById('signature-x').value = Math.round(x);
    document.getElementById('signature-y').value = Math.round(y);
}

// Signature handling
function handleSignatureMethodChange(event) {
    const drawContainer = document.getElementById('draw-signature');
    const uploadContainer = document.getElementById('upload-signature');
    
    if (event.target.value === 'draw') {
        drawContainer.style.display = 'block';
        uploadContainer.style.display = 'none';
    } else {
        drawContainer.style.display = 'none';
        uploadContainer.style.display = 'block';
    }
}

function handleSignaturePhotoUpload(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    if (!file.type.startsWith('image/')) {
        showError('Lütfen sadece resim dosyası yükleyin.');
        return;
    }
    
    const reader = new FileReader();
    reader.onload = function(e) {
        const preview = document.getElementById('photo-preview');
        preview.innerHTML = `<img src="${e.target.result}" style="max-width: 300px; max-height: 200px; border: 1px solid #ddd; border-radius: 5px;">`;
    };
    reader.readAsDataURL(file);
}

function clearCanvas() {
    if (signaturePad) {
        signaturePad.clear();
    }
}

function undoSignature() {
    if (signaturePad) {
        const data = signaturePad.toData();
        if (data.length > 0) {
            data.pop();
            signaturePad.fromData(data);
        }
    }
}

// PDF Signing
async function signPDF() {
    if (!currentPDF) {
        showError('Lütfen önce bir PDF yükleyin.');
        return;
    }
    
    let signatureData = null;
    const signatureMethod = document.querySelector('input[name="signature-method"]:checked').value;
    
    if (signatureMethod === 'draw') {
        if (signaturePad.isEmpty()) {
            showError('Lütfen önce imzanızı çizin.');
            return;
        }
        signatureData = signaturePad.toDataURL('image/png');
    } else {
        const signaturePhoto = document.getElementById('signature-photo').files[0];
        if (!signaturePhoto) {
            showError('Lütfen bir imza fotoğrafı yükleyin.');
            return;
        }
        
        const reader = new FileReader();
        reader.onload = function(e) {
            signPDFWithSignature(e.target.result);
        };
        reader.readAsDataURL(signaturePhoto);
        return;
    }
    
    signPDFWithSignature(signatureData);
}

function signPDFWithSignature(signatureData) {
    showLoading();
    
    const formData = new FormData();
    const pdfFile = document.getElementById('pdf-file').files[0];
    
    formData.append('pdf', pdfFile);
    formData.append('signature', signatureData);
    formData.append('x', document.getElementById('signature-x').value);
    formData.append('y', document.getElementById('signature-y').value);
    formData.append('page', document.getElementById('page-number').value);
    
    fetch('/sign_pdf', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(data => {
                throw new Error(data.error || 'Bilinmeyen hata');
            });
        }
        return response.blob();
    })
    .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'imzali_belge.pdf';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
        showSuccess('PDF başarıyla imzalandı ve indirildi.');
    })
    .catch(error => {
        showError('PDF imzalama hatası: ' + error.message);
    })
    .finally(() => {
        hideLoading();
    });
}

// Report Generation
function addProduct() {
    const productsList = document.getElementById('products-list');
    const productRow = document.createElement('div');
    productRow.className = 'product-row';
    productRow.innerHTML = `
        <input type="text" name="product_name[]" placeholder="Ürün/Hizmet Adı" required>
        <input type="number" name="quantity[]" placeholder="Miktar" min="1" required>
        <input type="number" name="price[]" placeholder="Birim Fiyat" step="0.01" min="0" required>
        <button type="button" onclick="removeProduct(this)">Sil</button>
    `;
    productsList.appendChild(productRow);
    
    // Add event listeners to new inputs
    const inputs = productRow.querySelectorAll('input');
    inputs.forEach(input => {
        input.addEventListener('input', calculateTotal);
    });
}

function removeProduct(button) {
    button.parentElement.remove();
    calculateTotal();
}

function calculateTotal() {
    const quantities = document.querySelectorAll('input[name="quantity[]"]');
    const prices = document.querySelectorAll('input[name="price[]"]');
    
    let total = 0;
    
    for (let i = 0; i < quantities.length; i++) {
        const quantity = parseFloat(quantities[i].value) || 0;
        const price = parseFloat(prices[i].value) || 0;
        total += quantity * price;
    }
    
    document.getElementById('total-amount').textContent = total.toFixed(2);
    document.getElementById('total-input').value = total;
}

async function handleReportSubmit(event) {
    event.preventDefault();
    showLoading();
    
    const formData = new FormData(event.target);
    const data = {};
    
    // Convert FormData to JSON
    for (let [key, value] of formData.entries()) {
        if (key.includes('[]')) {
            const cleanKey = key.replace('[]', '');
            if (!data[cleanKey]) data[cleanKey] = [];
            data[cleanKey].push(value);
        } else {
            data[key] = value;
        }
    }
    
    // Convert product arrays to objects
    const products = [];
    if (data.product_name) {
        for (let i = 0; i < data.product_name.length; i++) {
            if (data.product_name[i]) {
                products.push({
                    name: data.product_name[i],
                    quantity: parseFloat(data.quantity[i]) || 0,
                    price: parseFloat(data.price[i]) || 0,
                    total: (parseFloat(data.quantity[i]) || 0) * (parseFloat(data.price[i]) || 0)
                });
            }
        }
    }
    
    data.products = products;
    
    fetch('/generate_report', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(data)
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(data => {
                throw new Error(data.error || 'Bilinmeyen hata');
            });
        }
        return response.blob();
    })
    .then(blob => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'rapor.pdf';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
        showSuccess('Rapor başarıyla oluşturuldu ve indirildi.');
    })
    .catch(error => {
        showError('Rapor oluşturma hatası: ' + error.message);
    })
    .finally(() => {
        hideLoading();
    });
}

// Utility functions
function showLoading() {
    document.getElementById('loading').style.display = 'flex';
}

function hideLoading() {
    document.getElementById('loading').style.display = 'none';
}

function showError(message) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.textContent = message;
    
    const container = document.querySelector('.container');
    container.insertBefore(errorDiv, container.firstChild);
    
    setTimeout(() => {
        errorDiv.remove();
    }, 5000);
}

function showSuccess(message) {
    const successDiv = document.createElement('div');
    successDiv.className = 'success-message';
    successDiv.textContent = message;
    
    const container = document.querySelector('.container');
    container.insertBefore(successDiv, container.firstChild);
    
    setTimeout(() => {
        successDiv.remove();
    }, 5000);
}