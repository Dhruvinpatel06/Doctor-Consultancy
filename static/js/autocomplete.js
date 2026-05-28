/*
 * static/js/autocomplete.js
 * ──────────────────────────
 * Universal, keyboard-accessible predictive autocomplete engine.
 */

let debounceTimer = null;

function escapeRegExp(string) {
    return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

/**
 * Universal predictive autocomplete engine with keyboard support and highlighted matching.
 */
function initPredictiveAutocomplete({ inputEl, dropdownEl, source, onSelect, minLength = 1, renderItem = null }) {
    if (!inputEl || !dropdownEl) return;

    let currentFocusIndex = -1;

    // Helper to hide dropdown
    function hideDropdown() {
        dropdownEl.style.display = 'none';
        dropdownEl.innerHTML = '';
        currentFocusIndex = -1;
    }

    // Helper to position dropdown below input element
    function positionDropdown() {
        const parent = inputEl.offsetParent || document.body;
        
        // Let's set standard classes
        dropdownEl.classList.add('autocomplete-dropdown');
        
        dropdownEl.style.position = 'absolute';
        dropdownEl.style.top = (inputEl.offsetTop + inputEl.offsetHeight) + 'px';
        dropdownEl.style.left = inputEl.offsetLeft + 'px';
        dropdownEl.style.width = inputEl.offsetWidth + 'px';
        dropdownEl.style.zIndex = '10000';
    }

    // Single mousedown event listener for item selection
    dropdownEl.addEventListener('mousedown', function(e) {
        const item = e.target.closest('.autocomplete-item');
        if (item) {
            e.preventDefault(); // Prevent blur event on input
            if (onSelect) {
                onSelect(item);
            } else {
                inputEl.value = item.getAttribute('data-value') || item.textContent.trim();
                // trigger input/change events
                inputEl.dispatchEvent(new Event('input', { bubbles: true }));
                inputEl.dispatchEvent(new Event('change', { bubbles: true }));
            }
            hideDropdown();
        }
    });

    // Keyboard navigation helper
    function setActiveItem(items) {
        if (!items || items.length === 0) return;
        
        // Remove active focus from all
        items.forEach(item => item.classList.remove('autocomplete-focus'));
        
        if (currentFocusIndex >= items.length) currentFocusIndex = 0;
        if (currentFocusIndex < 0) currentFocusIndex = items.length - 1;
        
        const activeItem = items[currentFocusIndex];
        activeItem.classList.add('autocomplete-focus');
        
        // Scroll into view
        activeItem.scrollIntoView({ block: 'nearest' });
    }

    // Input events
    inputEl.addEventListener('input', function() {
        const q = this.value.trim();
        
        if (debounceTimer) clearTimeout(debounceTimer);
        
        if (q.length < minLength) {
            hideDropdown();
            return;
        }

        debounceTimer = setTimeout(async () => {
            try {
                let matches = [];
                if (typeof source === 'function') {
                    matches = await source(q);
                } else if (Array.isArray(source)) {
                    const lowQ = q.toLowerCase();
                    matches = source.filter(item => {
                        if (typeof item === 'string') {
                            return item.toLowerCase().includes(lowQ);
                        } else if (item && typeof item === 'object') {
                            return (item.name || item.value || '').toLowerCase().includes(lowQ);
                        }
                        return false;
                    });
                }

                if (matches && matches.length > 0) {
                    let html = '';
                    matches.forEach(m => {
                        if (renderItem) {
                            html += renderItem(m, q);
                        } else {
                            const val = typeof m === 'string' ? m : (m.value || m.name || '');
                            const regex = new RegExp(`(${escapeRegExp(q)})`, 'gi');
                            const highlightedVal = val.replace(regex, '<span class="autocomplete-highlight">$1</span>');
                            html += `<div class="autocomplete-item" data-value="${val}">
                                ${highlightedVal}
                            </div>`;
                        }
                    });
                    dropdownEl.innerHTML = html;
                    positionDropdown();
                    dropdownEl.style.display = 'block';
                    currentFocusIndex = -1;
                } else {
                    hideDropdown();
                }
            } catch (err) {
                console.error("Autocomplete error:", err);
            }
        }, 150);
    });

    // Keyboard navigation handlers
    inputEl.addEventListener('keydown', function(e) {
        if (dropdownEl.style.display === 'none') return;

        const items = dropdownEl.querySelectorAll('.autocomplete-item');
        if (items.length === 0) return;

        if (e.key === 'ArrowDown') {
            e.preventDefault();
            currentFocusIndex++;
            setActiveItem(items);
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            currentFocusIndex--;
            setActiveItem(items);
        } else if (e.key === 'Enter') {
            if (currentFocusIndex > -1 && items[currentFocusIndex]) {
                e.preventDefault();
                const item = items[currentFocusIndex];
                if (onSelect) {
                    onSelect(item);
                } else {
                    inputEl.value = item.getAttribute('data-value') || item.textContent.trim();
                    inputEl.dispatchEvent(new Event('input', { bubbles: true }));
                    inputEl.dispatchEvent(new Event('change', { bubbles: true }));
                }
                hideDropdown();
            }
        } else if (e.key === 'Escape') {
            e.preventDefault();
            hideDropdown();
        }
    });

    // Hide dropdown on blur / click outside
    inputEl.addEventListener('blur', function() {
        setTimeout(hideDropdown, 250);
    });
    
    window.addEventListener('resize', function() {
        if (dropdownEl.style.display !== 'none') {
            positionDropdown();
        }
    });
}

/**
 * Backwards-compatibility wrapper for doctor dashboard medicine inventory panel.
 */
function initMedicineSearch(inputEl, dropdownEl, onSelect) {
    initPredictiveAutocomplete({
        inputEl: inputEl,
        dropdownEl: dropdownEl,
        minLength: 1,
        source: async function(q) {
            const res = await apiFetch(`/api/pharmacist/medicine/search?q=${encodeURIComponent(q)}`);
            return res.matches || [];
        },
        renderItem: function(m, query) {
            const regex = new RegExp(`(${escapeRegExp(query)})`, 'gi');
            const highlightedName = m.medicine_name.replace(regex, '<span class="autocomplete-highlight">$1</span>');
            return `
                <div class="autocomplete-item" data-id="${m.medicine_id}" data-name="${m.medicine_name}" data-price="${m.unit_price}">
                    <strong>${highlightedName}</strong> 
                    <small class="color-muted">(Stock: ${m.stock_qty})</small>
                </div>
            `;
        },
        onSelect: function(itemEl) {
            const medicine = {
                medicine_id: itemEl.getAttribute('data-id'),
                medicine_name: itemEl.getAttribute('data-name'),
                unit_price: itemEl.getAttribute('data-price')
            };
            onSelect(medicine);
            inputEl.value = '';
        }
    });
}

window.initPredictiveAutocomplete = initPredictiveAutocomplete;
window.initMedicineSearch = initMedicineSearch;
