// frontend/script.js
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('symptom-form');
    const responseMessage = document.getElementById('response-message');
    const formError = document.getElementById('form-error');
    const submitButton = document.getElementById('submit-btn');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        
        formError.style.display = 'none';
        responseMessage.className = '';
        responseMessage.innerHTML = '';

        if (!validateForm()) {
            return; // Stop submission if validation fails
        }
        
        submitButton.disabled = true;
        submitButton.textContent = 'Processing...';

        const formData = new FormData(form);
        const patientData = {
            name: formData.get('name'),
            dob: formData.get('dob'),
            gender: formData.get('gender'),
            contact: formData.get('contact'),
            address_line1: formData.get('address_line1'),
            city: formData.get('city'),
            pincode: formData.get('pincode'),
            symptoms: formData.getAll('symptoms'),
            allergies: formData.get('allergies'),
            medical_history_checklist: formData.getAll('medical_history_checklist'),
            history: formData.get('history')
        };
        
        try {
            const response = await fetch('http://127.0.0.1:5000/api/submit', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(patientData),
            });

            const result = await response.json();

            if (response.ok) {
                responseMessage.className = 'success-message';
                responseMessage.innerHTML = `
                    <strong>Success! Your report has been generated.</strong><br>
                    Report ID: <strong>${result.patientId}</strong> | Token: <strong>${result.waitingToken}</strong><br>
                    Priority: <strong>${result.priority}</strong> | Estimated Wait: <strong>${result.estimatedWait}</strong>`;
                form.reset();
            } else {
                throw new Error(result.message || 'An unknown server error occurred.');
            }
        } catch (error) {
            displayError(`Submission Failed: ${error.message}`);
        } finally {
            submitButton.disabled = false;
            submitButton.textContent = 'Generate Triage Report';
        }
    });

    function validateForm() {
        // Collect all form values for validation
        const name = form.elements['name'].value.trim();
        const dob = form.elements['dob'].value;
        const contact = form.elements['contact'].value.trim();
        const address = form.elements['address_line1'].value.trim();
        const city = form.elements['city'].value.trim();
        const pincode = form.elements['pincode'].value.trim();
        const pincodeRegex = /^\d{6}$/;
        const checkedSymptoms = form.querySelectorAll('input[name="symptoms"]:checked').length;
        const consent = form.elements['consent'].checked;

        // Regex for validation
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        const phoneRegex = /^(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}$/;

        // Perform checks sequentially
        if (!name) return displayError('Please enter your full name.');
        if (!dob) return displayError('Please select your date of birth.');
        if (new Date(dob) > new Date()) return displayError('Date of birth cannot be in the future.');

        // NEW: Add validation checks for address
        if (!address) return displayError('Please enter your street address.');
        if (!city) return displayError('Please enter your city.');
        if (!pincodeRegex.test(pincode)) return displayError('Please enter a valid 6-digit pincode.');

        if (checkedSymptoms === 0) return displayError('Please select at least one symptom.');
        if (!consent) return displayError('You must consent to the terms to continue.');
        
        // If all checks pass
        return true;
    }
    
    function displayError(message) {
        formError.textContent = message;
        formError.style.display = 'block';
        return false; // Return false to indicate validation failure
    }
});
