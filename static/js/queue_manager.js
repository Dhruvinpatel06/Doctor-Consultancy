/*
 * static/js/queue_manager.js
 * ─────────────────────────
 * Shared queue management utilities for real-time dashboard updates.
 */

let refreshInterval = null;

function renderPriorityBadge(level) {
    if (level === 1) return '<span class="status-no-show">Critical</span>';
    if (level === 2) return '<span class="status-in-consultation">Major</span>';
    return '<span class="status-completed">General</span>';
}

async function loadReceptionistQueue() {
    const tableBody = document.getElementById('queue-tbody');
    if (!tableBody) return;

    try {
        const data = await apiFetch('/api/receptionist/queue');
        let html = '';
        if (data.queue && data.queue.length > 0) {
            data.queue.forEach(item => {
                const vitals = [];
                if (item.vitals_spo2) vitals.push(`SpO2: ${item.vitals_spo2}`);
                if (item.vitals_bp) vitals.push(`BP: ${item.vitals_bp}`);
                if (item.vitals_weight) vitals.push(`Wt: ${item.vitals_weight}`);
                
                html += `<tr>
                    <td class="mono">${item.appointment_id}</td>
                    <td>${renderPriorityBadge(item.priority_level)}</td>
                    <td>${item.patient_name} <br><small class="mono">${item.patient_id}</small></td>
                    <td>${item.doctor_name}</td>
                    <td>${item.initial_complaint || 'N/A'}</td>
                    <td>${vitals.length ? vitals.join(', ') : '<small>Pending</small>'}</td>
                </tr>`;
            });
        } else {
            html = `<tr class="no-data"><td colspan="6">Queue is completely empty.</td></tr>`;
        }
        tableBody.innerHTML = html;
    } catch (err) {
        console.error("Queue load error", err);
    }
}

function startQueueRefresh(intervalMs = 10000, callback = loadReceptionistQueue) {
    if (refreshInterval) clearInterval(refreshInterval);
    callback(); // Initial load
    refreshInterval = setInterval(callback, intervalMs);
}

function stopQueueRefresh() {
    if (refreshInterval) {
        clearInterval(refreshInterval);
        refreshInterval = null;
    }
}

// Ensure globally accessible
window.loadReceptionistQueue = loadReceptionistQueue;
window.startQueueRefresh = startQueueRefresh;
window.stopQueueRefresh = stopQueueRefresh;
window.renderPriorityBadge = renderPriorityBadge;

async function loadDoctorQueue(doctorId) {
    const queueDiv = document.getElementById('doctor-queue-list');
    if (!queueDiv) return;

    try {
        const data = await apiFetch(`/api/doctor/queue/${doctorId}`);
        let html = '';
        if (data.queue && data.queue.length > 0) {
            data.queue.forEach(item => {
                const vitals = [];
                if (item.vitals_spo2) vitals.push(`SpO2: ${item.vitals_spo2}`);
                if (item.vitals_bp) vitals.push(`BP: ${item.vitals_bp}`);
                if (item.vitals_weight) vitals.push(`Wt: ${item.vitals_weight}`);
                
                html += `
                <div class="card mb-3" style="padding: 1rem;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                        <strong>${item.patient_name} <small class="mono color-muted">(${item.patient_id})</small></strong>
                        ${renderPriorityBadge(item.priority_level)}
                    </div>
                    <p style="margin-bottom: 0.5rem;"><strong>Complaint:</strong> ${item.initial_complaint || 'N/A'}</p>
                    <p style="margin-bottom: 0.5rem;"><strong>Vitals:</strong> ${vitals.length ? vitals.join(', ') : 'Pending'}</p>
                    <div style="display: flex; gap: 0.5rem;">
                        <button class="btn btn-outline" onclick="overridePatient('${item.appointment_id}')" style="flex: 1;">Override</button>
                        <button class="btn btn-primary" onclick="startConsultationById('${item.appointment_id}')" style="flex: 1;">Consult</button>
                    </div>
                </div>`;
            });
        } else {
            html = `<p class="color-muted text-center" style="margin-top: 2rem;">Queue is empty.</p>`;
        }
        queueDiv.innerHTML = html;
    } catch (err) {
        console.error("Queue load error", err);
    }
}

async function callNext(doctorId) {
    try {
        const data = await apiFetch('/api/doctor/call-next', {
            method: 'POST',
            body: JSON.stringify({ doctor_id: doctorId })
        });
        
        if (!data.appointment) {
            showToast("Queue is empty", "info");
            return null;
        }
        
        showToast(`Called patient: ${data.appointment.patient_name}`, "success");
        await loadDoctorQueue(doctorId);
        return data.appointment;
    } catch (err) {
        showToast(err.message, "error");
        return null;
    }
}

async function overridePatient(apptId) {
    const userJson = sessionStorage.getItem("currentUser");
    const doctorId = userJson ? JSON.parse(userJson).userId : null;
    
    try {
        await apiFetch(`/api/doctor/override/${apptId}`, {
            method: 'POST',
            body: JSON.stringify({ doctor_id: doctorId })
        });
        showToast("Patient moved to front of queue", "success");
        if (doctorId) {
            await loadDoctorQueue(doctorId);
        }
    } catch (err) {
        showToast(err.message, "error");
    }
}

window.loadDoctorQueue = loadDoctorQueue;
window.callNext = callNext;
window.overridePatient = overridePatient;
