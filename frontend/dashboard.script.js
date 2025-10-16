document.addEventListener('DOMContentLoaded', () => {
    // --- State Management ---
    let allPatients = [];
    let selectedPatientId = null;
    let activeTab = 'Waiting';

    // --- DOM Elements ---
    const patientTableBody = document.getElementById('patient-queue-table');
    const activePatientsList = document.getElementById('active-patients-list');
    const detailPlaceholder = document.getElementById('detail-placeholder');
    const detailContent = document.getElementById('detail-content');
    const tabs = document.querySelectorAll('.tab');
    const searchInput = document.getElementById('search-input');
    const statElements = {
        total: document.getElementById('stat-total'),
        high: document.getElementById('stat-high'),
        review: document.getElementById('stat-review')
    };
    // This will be changed to the server's public IP in the final deployment step
    const API_BASE_URL = 'http://127.0.0.1:5000/api';

    // --- Clock ---
    const updateClock = () => document.getElementById('live-clock').textContent = new Date().toLocaleTimeString('en-US');
    setInterval(updateClock, 1000);
    updateClock();

    // --- Rendering Functions ---
    const renderAll = () => {
        renderMainTable();
        renderActivePatients();
        renderDetailPanel();
        updateStats();
    };

    const renderMainTable = () => {
        patientTableBody.innerHTML = '';
        const searchTerm = searchInput.value.toLowerCase();
        
        const filteredPatients = allPatients.filter(p => {
            const matchesTab = p.status === activeTab;
            const matchesSearch = (p.name || '').toLowerCase().includes(searchTerm) || (p.patientId || '').toLowerCase().includes(searchTerm);
            return matchesTab && matchesSearch;
        });

        filteredPatients.sort((a, b) => {
            const priorityOrder = { 'High': 3, 'Medium': 2, 'Low': 1 };
            if (priorityOrder[a.priority] !== priorityOrder[b.priority]) {
                return priorityOrder[b.priority] - priorityOrder[a.priority];
            }
            return new Date(b.submissionTime) - new Date(a.submissionTime);
        });

        if (filteredPatients.length === 0) {
            patientTableBody.innerHTML = `<tr><td colspan="4" style="text-align:center; padding: 20px;">No patients in this list.</td></tr>`;
            return;
        }

        filteredPatients.forEach(p => {
            const row = document.createElement('tr');
            row.dataset.patientId = p.patientId;
            row.addEventListener('click', () => handlePatientSelect(p.patientId));
            const formattedTime = new Date(p.submissionTime).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
            
            row.innerHTML = `
                <td><span class="priority-tag priority-${(p.priority || 'low').toLowerCase()}">${p.priority}</span></td>
                <td>${p.name}</td>
                <td>${p.patientId}</td>
                <td>${formattedTime}</td>
            `;
            patientTableBody.appendChild(row);
        });
    };

    const renderActivePatients = () => {
        activePatientsList.innerHTML = '';
        const reviewPatients = allPatients.filter(p => p.status === 'Under Review');

        if (reviewPatients.length === 0) {
            activePatientsList.innerHTML = '<p style="color: #6c757d; padding: 10px;">No patients are currently under review.</p>';
        }

        reviewPatients.forEach(p => {
            const card = document.createElement('div');
            card.className = 'active-patient-card';
            if (p.patientId === selectedPatientId) card.classList.add('selected');
            card.addEventListener('click', () => handlePatientSelect(p.patientId));

            card.innerHTML = `
                <div class="active-card-name">${p.name}</div>
                <div class="active-card-id">${p.patientId}</div>
                <div class="active-card-priority priority-tag priority-${(p.priority || 'low').toLowerCase()}">${p.priority}</div>
            `;
            activePatientsList.appendChild(card);
        });
    };

    // --- FINAL CHANGE: This function now gets a secure URL from the backend ---
    const viewReport = async (patientId) => {
        try {
            const response = await fetch(`${API_BASE_URL}/reports/${patientId}/url`);
            const data = await response.json();
            if (data.url) {
                window.open(data.url, '_blank');
            } else {
                throw new Error('No URL returned from server');
            }
        } catch (error) {
            console.error("Failed to get report URL:", error);
            alert("Could not retrieve the patient report. It may not exist in storage.");
        }
    };

    const renderDetailPanel = () => {
        if (!selectedPatientId) {
            detailPlaceholder.style.display = 'block';
            detailContent.style.display = 'none';
            return;
        }
        
        const patient = allPatients.find(p => p.patientId === selectedPatientId);
        if (!patient) return;

        detailPlaceholder.style.display = 'none';
        detailContent.style.display = 'block';
        
        const actionButtons = patient.status === 'Under Review' ? `
            <button class="action-btn" onclick="updateStatus('${patient.patientId}', 'Completed')"><i class="fa-solid fa-check"></i> Mark as Completed</button>
            <button class="action-btn" onclick="updateStatus('${patient.patientId}', 'Waiting')"><i class="fa-solid fa-arrow-left"></i> Return to Queue</button>
        ` : '';
        
        detailContent.innerHTML = `
            <div class="detail-header"><h2>${patient.name}</h2><p>Status: <strong>${patient.status}</strong></p></div>
            <div class="detail-section"><h3>Vitals & Triage</h3><dl class="detail-info"><dt>Priority</dt><dd>${patient.priority}</dd><dt>Token</dt><dd>${patient.token}</dd></dl></div>
            <div class="detail-section"><h3>Patient Data</h3><dl class="detail-info"><dt>Patient ID</dt><dd>${patient.patientId}</dd><dt>Submitted</dt><dd>${new Date(patient.submissionTime).toLocaleString()}</dd></dl></div>
            <div class="detail-actions">
                <button class="action-btn btn-view" onclick="viewReport('${patient.patientId}')"><i class="fa-solid fa-file-lines"></i> View Full Report (PDF)</button>
                ${actionButtons}
            </div>
        `;
    };

    const updateStats = () => {
        statElements.total.textContent = allPatients.length;
        statElements.high.textContent = allPatients.filter(p => p.status === 'Waiting' && p.priority === 'High').length;
        statElements.review.textContent = allPatients.filter(p => p.status === 'Under Review').length;
    };
    
    // --- Data & Event Handling ---
    const fetchData = async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/patients`);
            allPatients = await response.json();
            renderAll();
        } catch (error) { 
            console.error("Fetch Error:", error);
            // Optionally, show an error message on the dashboard itself
        }
    };

    const handlePatientSelect = (patientId) => {
        const patient = allPatients.find(p => p.patientId === patientId);
        if (!patient) return;
        
        selectedPatientId = patientId;

        if (patient.status === 'Waiting') {
            updateStatus(patientId, 'Under Review');
        } else {
            renderAll(); // For selections in "Active" or "Completed" lists
        }
    };
    
    window.updateStatus = async (patientId, newStatus) => {
        try {
            await fetch(`${API_BASE_URL}/patients/${patientId}/status`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ status: newStatus })
            });
            if (newStatus !== 'Under Review') {
                selectedPatientId = null;
            }
            fetchData();
        } catch (error) { console.error('Update Error:', error); }
    };
    
    tabs.forEach(tab => {
        tab.addEventListener('click', () => {
            tabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            activeTab = tab.dataset.status;
            selectedPatientId = null;
            renderAll();
        });
    });
    
    searchInput.addEventListener('input', renderMainTable);

    // --- Initial Load & Refresh ---
    fetchData();
    setInterval(fetchData, 15000);
});
