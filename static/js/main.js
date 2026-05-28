/*
 * static/js/main.js
 * ───────────────────
 * Shared JavaScript utilities consumed by every dashboard page.
 *
 * Public API (Req 8):
 *   apiFetch(endpoint, options)   — fetch wrapper; throws on non-2xx status
 *   showToast(message, type)      — toast notification (top-right, auto-dismiss 3s)
 *   formatDate(str)               — Oracle DATE string → "DD Mon YYYY"
 */

// ── Global Interval Tracking (Robust 401 polling termination) ─────────────────
const _originalSetInterval = window.setInterval;
const _originalClearInterval = window.clearInterval;
window._activeIntervals = [];

window.setInterval = function(callback, delay, ...args) {
    const id = _originalSetInterval(callback, delay, ...args);
    window._activeIntervals.push(id);
    return id;
};

window.clearInterval = function(id) {
    _originalClearInterval(id);
    window._activeIntervals = window._activeIntervals.filter(x => x !== id);
};

window.clearAllIntervals = function() {
    window._activeIntervals.forEach(_originalClearInterval);
    window._activeIntervals = [];
};

// Sync session logout across all open browser tabs
window.addEventListener('storage', function(e) {
    if (e.key === 'logged-out') {
        try {
            if (typeof window.clearAllIntervals === 'function') {
                window.clearAllIntervals();
            }
            if (typeof window.stopQueueRefresh === 'function') {
                window.stopQueueRefresh();
            }
        } catch (err) {}
        try {
            sessionStorage.removeItem('currentUser');
        } catch (err) {}
        if (window.location.pathname !== '/' && window.location.pathname !== '/logout') {
            window.location.href = '/';
        }
    }
});

// ── apiFetch ────────────────────────────────────────────────────────────────────

/**
 * Wrapper around the Fetch API that returns parsed JSON and throws a typed
 * Error on HTTP status codes outside the 200–299 range.
 *
 * @param {string} endpoint   Full or relative URL (e.g. "/api/patient/doctors")
 * @param {Object} [options]  Standard fetch options (method, body, headers, …)
 * @returns {Promise<any>}    Parsed JSON response body
 * @throws {Error}            Error thrown when response is not ok — message
 *                            taken from JSON body "error" field if present.
 */
async function apiFetch(endpoint, options = {}) {
    const response = await fetch(endpoint, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {}),
        },
    });

    const data = await response.json().catch(() => null);

    if (!response.ok) {
        if (response.status === 401) {
            try {
                if (typeof window.clearAllIntervals === 'function') {
                    window.clearAllIntervals();
                }
                if (typeof window.stopQueueRefresh === 'function') {
                    window.stopQueueRefresh();
                }
            } catch (err) {}
            try {
                sessionStorage.removeItem('currentUser');
            } catch (err) {}
            try {
                // Broadcast logout event to other tabs to immediately halt their polling
                localStorage.setItem('logged-out', Date.now().toString());
            } catch (err) {}
            if (window.location.pathname !== '/' && window.location.pathname !== '/logout') {
                window.location.href = '/';
            }
        }
        throw new Error(
            (data && data.error) || response.statusText || "Request failed"
        );
    }

    return data;
}

// ── showToast ───────────────────────────────────────────────────────────────────

let _toastCounter = 0;   // unique id for each toast element

/**
 * Render a transient notification in the top-right corner.
 * The notification auto-dismisses after 3 seconds.
 *
 * @param {string} message   Text to display
 * @param {string} [type]    "success" (green) or "error" (red)
 */
function showToast(message, type = "success") {
    const container = document.getElementById("toast-container");
    if (!container) return;

    const toast = document.createElement("div");
    const id = "toast-" + (++_toastCounter);

    toast.id = id;
    toast.className = "toast toast-" + type;
    toast.textContent = message;

    container.appendChild(toast);

    // Trigger CSS transition on next frame
    requestAnimationFrame(() => {
        requestAnimationFrame(() => {
            toast.classList.add("toast-visible");
        });
    });

    // Auto-dismiss after 3s
    setTimeout(() => {
        toast.classList.remove("toast-visible");
        toast.addEventListener("transitionend", function handler() {
            toast.remove();
            toast.removeEventListener("transitionend", handler);
        });
    }, 3000);
}

// ── formatDate ─────────────────────────────────────────────────────────────────

/**
 * Convert an Oracle DATE ISO string to a human-readable "DD Mon YYYY" string.
 *
 * Accepts: ISO datetime "2024-03-15T00:00:00", short date "2024-03-15",
 *          or space-separated "2024-03-15 10:30:00"
 *
 * @param {string} str  Date string from the Flask API
 * @returns {string}    e.g. "15 Mar 2024"
 */
function formatDate(str) {
    if (!str) return "";
    var MONTHS = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    ];

    // ISO datetime (with T or space separator)
    var match = String(str).match(
        /(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2})(?::(\d{2}))?/
    );
    if (match) {
        return Number(match[3]) + " " + MONTHS[Number(match[2]) - 1] + " " + match[1];
    }

    // Short date YYYY-MM-DD (first 10 chars)
    var short = String(str).slice(0, 10);
    var m2 = short.match(/^(\d{4})-(\d{2})-(\d{2})$/);
    if (m2) {
        return Number(m2[3]) + " " + MONTHS[Number(m2[2]) - 1] + " " + m2[1];
    }

    return str;
}

// ── makeTableSortable ───────────────────────────────────────────────────────────

/**
 * Marks table headers as sortable.
 * Actual sorting is handled dynamically by the global delegated click listener.
 *
 * @param {HTMLTableElement} table
 */
function makeTableSortable(table) {
    if (!table) return;
    var headers = table.querySelectorAll('thead th, tr:first-child th');
    if (!headers.length) {
        var firstRow = table.querySelector('tr');
        if (firstRow) headers = firstRow.querySelectorAll('th');
    }
    headers.forEach(function(th) {
        var label = th.textContent.replace(/[↑↓]/g, '').trim().toLowerCase();
        if (['action', 'actions', 'vitals', 'edit', 'delete', ''].includes(label) || th.classList.contains('non-sortable')) return;
        
        th.classList.add('sortable');
        th.style.cursor = 'pointer';
        th.style.userSelect = 'none';
        if (!th.getAttribute('data-sort')) {
            th.setAttribute('data-sort', 'none');
        }
    });
}

// ── Global Event-Delegated Table Sorting Click Listener ─────────────────────────
document.addEventListener('click', function(e) {
    var th = e.target.closest('th');
    if (!th) return;
    var table = th.closest('table');
    if (!table) return;
    
    // Check if the th is sortable
    var label = th.textContent.replace(/[↑↓]/g, '').trim().toLowerCase();
    if (['action', 'actions', 'vitals', 'edit', 'delete', ''].includes(label) || th.classList.contains('non-sortable')) return;
    
    // Initialize hover style / sorting attributes on all sortable headers in this table
    var headers = Array.from(table.querySelectorAll('thead th, tr:first-child th'));
    headers.forEach(function(h) {
        var hLabel = h.textContent.replace(/[↑↓]/g, '').trim().toLowerCase();
        if (!['action', 'actions', 'vitals', 'edit', 'delete', ''].includes(hLabel) && !h.classList.contains('non-sortable')) {
            if (!h.classList.contains('sortable')) {
                h.classList.add('sortable');
            }
            if (!h.getAttribute('data-sort')) {
                h.setAttribute('data-sort', 'none');
            }
        }
    });

    var colIdx = Array.from(th.parentNode.children).indexOf(th);
    var state = th.getAttribute('data-sort') || 'none';
    var tbody = table.querySelector('tbody') || table;
    
    var rows = Array.from(tbody.querySelectorAll('tr')).filter(function(r) {
        // Skip header rows or nested rows inside tbody
        return !r.querySelector('th') && r.parentNode === tbody;
    });

    if (rows.length <= 1 && state === 'none') return; // nothing to sort

    // Store original order on the table if not already cached
    if (!table._originalRows) {
        table._originalRows = rows.map(function(r) { return r.cloneNode(true); });
    }

    // Reset all headers' sorting indicator texts and states except the active one
    headers.forEach(function(h) {
        if (h !== th) {
            h.setAttribute('data-sort', 'none');
            h.textContent = h.textContent.replace(/ [↑↓]$/, '');
        }
    });

    var MONTH_MAP = {Jan:0,Feb:1,Mar:2,Apr:3,May:4,Jun:5,Jul:6,Aug:7,Sep:8,Oct:9,Nov:10,Dec:11};

    function parseCell(text) {
        text = text.trim();
        // DD Mon YYYY date parse
        var dm = text.match(/^(\d{1,2})\s([A-Za-z]{3})\s(\d{4})$/);
        if (dm) return new Date(+dm[3], MONTH_MAP[dm[2]] || 0, +dm[1]).getTime();
        // Standard ISO date-time parse (YYYY-MM-DD HH:MM:SS or YYYY-MM-DD)
        var iso = text.match(/^(\d{4})-(\d{2})-(\d{2})(?:[T ](\d{2}):(\d{2})(?::(\d{2}))?)?$/);
        if (iso) {
            return new Date(
                +iso[1],
                +iso[2] - 1,
                +iso[3],
                iso[4] ? +iso[4] : 0,
                iso[5] ? +iso[5] : 0,
                iso[6] ? +iso[6] : 0
            ).getTime();
        }
        // Numeric and currency values parse
        var num = parseFloat(text.replace(/[₹$,]/g, ''));
        if (!isNaN(num) && text !== '') return num;
        return text.toLowerCase();
    }

    var nextState = 'none';
    if (state === 'none') nextState = 'asc';
    else if (state === 'asc') nextState = 'desc';
    else nextState = 'none';

    th.setAttribute('data-sort', nextState);
    th.textContent = th.textContent.replace(/ [↑↓]$/, '');

    if (nextState === 'asc') {
        rows.sort(function(a, b) {
            var ca = parseCell((a.cells[colIdx] || {}).textContent || '');
            var cb = parseCell((b.cells[colIdx] || {}).textContent || '');
            if (typeof ca === 'number' && typeof cb === 'number') return ca - cb;
            return String(ca).localeCompare(String(cb), undefined, {numeric: true});
        });
        th.textContent = th.textContent + ' ↑';
        rows.forEach(function(r) { tbody.appendChild(r); });
    } else if (nextState === 'desc') {
        rows.sort(function(a, b) {
            var ca = parseCell((a.cells[colIdx] || {}).textContent || '');
            var cb = parseCell((b.cells[colIdx] || {}).textContent || '');
            if (typeof ca === 'number' && typeof cb === 'number') return cb - ca;
            return String(cb).localeCompare(String(ca), undefined, {numeric: true});
        });
        th.textContent = th.textContent + ' ↓';
        rows.forEach(function(r) { tbody.appendChild(r); });
    } else {
        // Restore original rows
        tbody.innerHTML = '';
        table._originalRows.forEach(function(r) {
            tbody.appendChild(r.cloneNode(true));
        });
        table._originalRows = null; // Clear cache so dynamic rows are captured fresh next time
    }
});

// ── initGlobalSearch ─────────────────────────────────────────────────────────────

/**
 * Wire up a global predictive search bar injected into the page header.
 * Queries GET /api/search?q=<term> and renders a floating dropdown with results
 * grouped by module (Patient, Doctor, Appointment).
 */
function initGlobalSearch() {
    var nav = document.querySelector('header nav');
    if (!nav) return;

    // Duplicate guard: prevent multiple widgets
    if (document.getElementById('global-search-wrap')) return;

    // Inject the search widget before the theme button or as first nav element
    var wrapper = document.createElement('div');
    wrapper.id  = 'global-search-wrap';
    wrapper.style.cssText = 'position:relative; display:flex; align-items:center;';
    wrapper.innerHTML = [
        '<svg id="gs-icon" width="16" height="16" viewBox="0 0 24 24" fill="none"',
        ' stroke="currentColor" stroke-width="2.5"',
        ' style="position:absolute;left:10px;color:var(--clr-muted);pointer-events:none;">',
        '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
        '</svg>',
        '<input id="global-search-input" type="text" autocomplete="off"',
        ' placeholder="Search patients, doctors, appointments…"',
        ' style="padding:6px 12px 6px 34px; border:1px solid var(--clr-border);',
        ' border-radius:var(--radius-md); background:var(--clr-surface);',
        ' color:var(--clr-text); font-size:var(--text-sm); width:260px;',
        ' outline:none; transition:border-color .15s, box-shadow .15s, width .15s;">',
        '<div id="global-search-results"',
        ' style="display:none; position:absolute; top:calc(100% + 6px); left:0;',
        ' width:360px; background:var(--clr-surface); border:1px solid var(--clr-border);',
        ' border-radius:var(--radius-md); box-shadow:var(--shadow-lg);',
        ' z-index:9998; max-height:380px; overflow-y:auto; font-size:var(--text-sm);">',
        '</div>'
    ].join('');
    nav.insertBefore(wrapper, nav.firstChild);

    var input   = document.getElementById('global-search-input');
    var results = document.getElementById('global-search-results');
    var timer   = null;

    input.addEventListener('focus', function() {
        input.style.borderColor = 'var(--clr-primary)';
        input.style.boxShadow   = '0 0 0 3px var(--clr-primary-light)';
    });
    input.addEventListener('blur', function() {
        input.style.borderColor = '';
        input.style.boxShadow   = '';
        // Delay hide so clicks inside dropdown register
        setTimeout(function() { results.style.display = 'none'; }, 220);
    });

    input.addEventListener('input', function() {
        clearTimeout(timer);
        var q = input.value.trim();
        if (q.length < 2) { results.style.display = 'none'; return; }
        timer = setTimeout(function() { runSearch(q); }, 250);
    });

    function renderGroup(title, icon, type, items, fields, idField) {
        if (!items || !items.length) return '';
        var html = '<div style="padding:8px 12px 4px;font-size:10px;font-weight:700;'
                 + 'letter-spacing:.06em;text-transform:uppercase;color:var(--clr-muted);'
                 + 'border-bottom:1px solid var(--clr-border); background:var(--clr-primary-light);">'
                 + icon + '&nbsp;' + title + '</div>';
        items.slice(0, 5).forEach(function(item) {
            var primary   = item[fields[0]] || '';
            var secondary = fields.slice(1).map(function(f){ return item[f] || ''; })
                               .filter(Boolean).join(' · ');
            var idVal = item[idField] || '';
            var nameVal = (type === 'Appointment' ? item['patient_name'] : primary);
            html += '<div class="gs-row" style="padding:10px 14px;cursor:pointer;'
                  + 'border-bottom:1px solid var(--clr-border); transition:background .12s;"'
                  + ' onclick="handleGlobalSearchResultClick(\'' + type + '\', \'' + idVal + '\', \'' + nameVal.replace(/'/g, "\\'") + '\')">'
                  + '<div style="font-weight:600;color:var(--clr-text);">' + primary + '</div>'
                  + (secondary ? '<div style="font-size:11px;color:var(--clr-muted);">' + secondary + '</div>' : '')
                  + '</div>';
        });
        return html;
    }

    async function runSearch(q) {
        try {
            var data = await apiFetch('/api/search?q=' + encodeURIComponent(q));
            var html = '';

            html += renderGroup('Patients',     '👤', 'Patient', data.patients,
                                ['name', 'patient_id', 'phone'], 'patient_id');
            html += renderGroup('Doctors',      '🩺', 'Doctor', data.doctors,
                                ['name', 'doctor_id', 'specialization'], 'doctor_id');
            html += renderGroup('Appointments', '📅', 'Appointment', data.appointments,
                                ['appointment_id', 'patient_name', 'doctor_name', 'status'], 'appointment_id');

            if (!html) {
                html = '<div style="padding:16px;color:var(--clr-muted);text-align:center;">'
                     + 'No matches for "<strong>' + q + '</strong>"</div>';
            }
            results.innerHTML = html;
            results.style.display = 'block';
        } catch(e) {
            results.innerHTML = '<div style="padding:16px;color:var(--clr-muted);text-align:center;">Search unavailable</div>';
            results.style.display = 'block';
        }
    }
}

// ── handleGlobalSearchResultClick ────────────────────────────────────────────────

/**
 * Handle page-aware and context-dependent click events on predictive search matches
 *
 * @param {string} type - 'Patient' | 'Doctor' | 'Appointment'
 * @param {string} id - Selected record primary key ID
 * @param {string} name - Selected record text descriptor or name
 */
async function handleGlobalSearchResultClick(type, id, name) {
    var path = window.location.pathname;
    
    // 1. Receptionist Dashboard Context
    if (path.indexOf('/receptionist/') !== -1) {
        if (type === 'Patient') {
            if (typeof window.selectPatientForTriage === 'function') {
                window.selectPatientForTriage(id, name);
            } else {
                const walkinPid = document.getElementById('walkin-pid');
                if (walkinPid) {
                    if (typeof window.switchTab === 'function') window.switchTab('walkin');
                    walkinPid.value = id;
                    const wName = document.getElementById('w-name');
                    if (wName) wName.value = name;
                    showToast(`Patient ID ${id} populated in Walk-in booking.`, 'info');
                }
            }
        } else if (type === 'Doctor') {
            const walkinDoctor = document.getElementById('walkin-doctor');
            if (walkinDoctor) walkinDoctor.value = id;
            const slotDoctor = document.getElementById('slot-doctor');
            if (slotDoctor) slotDoctor.value = id;
            showToast(`Doctor ${name} selected in Receptionist forms!`, 'success');
        } else if (type === 'Appointment') {
            const selectEl = document.getElementById('triage-aid');
            if (selectEl) {
                if (typeof window.switchTab === 'function') window.switchTab('triage');
                await window.loadQueueAppointments();
                selectEl.value = id;
                showToast(`Appointment ${id} selected for Triage!`, 'success');
            }
        }
    } 
    // 2. Doctor Dashboard Context
    else if (path.indexOf('/doctor/') !== -1) {
        if (type === 'Appointment') {
            if (typeof window.startConsultationById === 'function') {
                window.startConsultationById(id);
            }
        } else if (type === 'Patient') {
            showToast(`Locating queued consultation slots for ${name}…`, 'info');
            var q = document.getElementById('doctor-queue-list');
            if (q) {
                var cards = q.querySelectorAll('.queue-card');
                var found = false;
                for (var i = 0; i < cards.length; i++) {
                    var card = cards[i];
                    if (card.textContent.includes(id) || card.textContent.includes(name)) {
                        var btn = card.querySelector('button');
                        if (btn) {
                            btn.click();
                            found = true;
                            break;
                        }
                    }
                }
                if (!found) {
                    showToast(`Patient ${name} is not in your active queue currently.`, 'warning');
                }
            }
        }
    } 
    // 3. Pharmacist Dashboard Context
    else if (path.indexOf('/pharmacist/') !== -1) {
        if (type === 'Patient') {
            showToast(`Filtering prescriptions for Patient: ${name}`, 'info');
            var pendingTbody = document.getElementById('pending-tbody');
            if (pendingTbody) {
                var rows = pendingTbody.querySelectorAll('tr');
                var found = false;
                for (var i = 0; i < rows.length; i++) {
                    var r = rows[i];
                    if (r.textContent.includes(id) || r.textContent.includes(name)) {
                        var btn = r.querySelector('button');
                        if (btn) {
                            btn.click();
                            found = true;
                            break;
                        }
                    }
                }
                if (!found) {
                    if (typeof window.switchPharmTab === 'function') {
                        window.switchPharmTab('history');
                    }
                    setTimeout(function() {
                        var historyTbody = document.getElementById('history-tbody');
                        if (historyTbody) {
                            var hrows = historyTbody.querySelectorAll('tr');
                            hrows.forEach(function(hr) {
                                if (hr.textContent.includes(id) || hr.textContent.includes(name)) {
                                    hr.style.backgroundColor = 'var(--clr-primary-light)';
                                } else {
                                    hr.style.backgroundColor = '';
                                }
                            });
                        }
                    }, 400);
                }
            }
        } else if (type === 'Appointment') {
            var pendingTbody = document.getElementById('pending-tbody');
            if (pendingTbody) {
                var rows = pendingTbody.querySelectorAll('tr');
                var found = false;
                for (var i = 0; i < rows.length; i++) {
                    var r = rows[i];
                    if (r.textContent.includes(id)) {
                        var btn = r.querySelector('button');
                        if (btn) {
                            btn.click();
                            found = true;
                            break;
                        }
                    }
                }
                if (!found) {
                    showToast(`Prescription for Appointment ${id} not found in pending list.`, 'warning');
                }
            }
        }
    }
}

// ── Expose on window ────────────────────────────────────────────────────────────
window.apiFetch                      = apiFetch;
window.showToast                     = showToast;
window.formatDate                    = formatDate;
window.makeTableSortable             = makeTableSortable;
window.initGlobalSearch              = initGlobalSearch;
window.handleGlobalSearchResultClick = handleGlobalSearchResultClick;

// ── Global Sorting Initialization ───────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function() {
    // Make existing static tables sortable
    document.querySelectorAll('table').forEach(makeTableSortable);

    // Watch for dynamically added tables
    var observer = new MutationObserver(function(mutations) {
        mutations.forEach(function(mutation) {
            mutation.addedNodes.forEach(function(node) {
                if (node.nodeType === 1) { // Element node
                    if (node.tagName === 'TABLE') {
                        makeTableSortable(node);
                    }
                    var innerTables = node.querySelectorAll('table');
                    if (innerTables.length) {
                        innerTables.forEach(makeTableSortable);
                    }
                }
            });
        });
    });
    observer.observe(document.body, { childList: true, subtree: true });
});

// "?"? Global Table Filtering (Req 10) "?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?"?
document.addEventListener('input', function(e) {
    const filterValue = e.target.value ? e.target.value.toLowerCase() : '';

    if (e.target.hasAttribute('data-filter-table')) {
        const tableId = e.target.getAttribute('data-filter-table');
        const table = document.getElementById(tableId);
        if (!table) return;
        
        const tbody = table.querySelector('tbody');
        if (!tbody) return;
        
        const rows = tbody.querySelectorAll('tr');
        rows.forEach(row => {
            const text = row.textContent.toLowerCase();
            if (text.includes(filterValue)) {
                row.style.display = '';
            } else {
                row.style.display = 'none';
            }
        });
    }

    if (e.target.hasAttribute('data-filter-list')) {
        const listId = e.target.getAttribute('data-filter-list');
        const list = document.getElementById(listId);
        if (!list) return;

        const items = list.children;
        for (let i = 0; i < items.length; i++) {
            const item = items[i];
            const text = item.textContent.toLowerCase();
            if (text.includes(filterValue)) {
                item.style.display = '';
            } else {
                item.style.display = 'none';
            }
        }
    }
});
