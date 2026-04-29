/**
 * ThunderSearch - Frontend Application
 * Handles search, autocomplete, filters, speed comparison
 */

const API = '';  // Same origin
let currentFilters = { category: null, brand: null, minPrice: null, maxPrice: null, minRating: null };
let currentSort = 'relevance';
let currentPage = 1;
let currentQuery = '';
let debounceTimer = null;

// ===== INIT =====
document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    setupSearch();
    setupFilters();
    setupHintChips();
});

// ===== STATS =====
async function loadStats() {
    try {
        const res = await fetch(`${API}/api/stats`);
        const data = await res.json();
        if (data.error) throw new Error(data.error);
        animateNumber('statProducts', data.total_products);
        animateNumber('statCategories', data.total_categories);
        animateNumber('statBrands', data.total_brands);
        document.getElementById('statRating').textContent = data.avg_rating;
    } catch (e) {
        console.warn('Stats load failed:', e);
        document.getElementById('statProducts').textContent = '!';
    }
}

function animateNumber(id, target) {
    const el = document.getElementById(id);
    let current = 0;
    const step = Math.max(1, Math.floor(target / 40));
    const interval = setInterval(() => {
        current += step;
        if (current >= target) { current = target; clearInterval(interval); }
        el.textContent = current.toLocaleString('vi-VN');
    }, 30);
}

// ===== SEARCH =====
function setupSearch() {
    const input = document.getElementById('searchInput');
    const clearBtn = document.getElementById('clearBtn');

    input.addEventListener('input', () => {
        const q = input.value.trim();
        clearBtn.classList.toggle('visible', q.length > 0);

        // Autocomplete (fast, 200ms debounce)
        clearTimeout(debounceTimer);
        if (q.length >= 1) {
            debounceTimer = setTimeout(() => fetchAutocomplete(q), 200);
        } else {
            hideAutocomplete();
        }
    });

    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            hideAutocomplete();
            currentPage = 1;
            currentQuery = input.value.trim();
            performSearch();
        }
    });

    clearBtn.addEventListener('click', () => {
        input.value = '';
        clearBtn.classList.remove('visible');
        currentQuery = '';
        hideAutocomplete();
        showEmptyState();
    });

    // Close autocomplete on outside click
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.search-container')) hideAutocomplete();
    });

    document.getElementById('sortSelect').addEventListener('change', (e) => {
        currentSort = e.target.value;
        currentPage = 1;
        performSearch();
    });
}

// ===== AUTOCOMPLETE =====
async function fetchAutocomplete(q) {
    try {
        const res = await fetch(`${API}/api/autocomplete?q=${encodeURIComponent(q)}`);
        const data = await res.json();
        renderAutocomplete(data.suggestions || []);
    } catch (e) {
        console.warn('Autocomplete error:', e);
    }
}

function renderAutocomplete(suggestions) {
    const dropdown = document.getElementById('autocomplete');
    if (!suggestions.length) { hideAutocomplete(); return; }

    dropdown.innerHTML = suggestions.map(s => `
        <div class="ac-item" data-query="${escapeAttr(s.name)}">
            <span class="ac-item-name">${escapeHtml(s.name)}</span>
            <span class="ac-item-meta">
                <span class="ac-item-cat">${escapeHtml(s.category)}</span>
                <span>${formatPrice(s.price)}</span>
            </span>
        </div>
    `).join('');

    dropdown.classList.add('visible');

    dropdown.querySelectorAll('.ac-item').forEach(item => {
        item.addEventListener('click', () => {
            document.getElementById('searchInput').value = item.dataset.query;
            document.getElementById('clearBtn').classList.add('visible');
            hideAutocomplete();
            currentQuery = item.dataset.query;
            currentPage = 1;
            performSearch();
        });
    });
}

function hideAutocomplete() {
    document.getElementById('autocomplete').classList.remove('visible');
}

// ===== MAIN SEARCH =====
async function performSearch() {
    if (!currentQuery) { showEmptyState(); return; }

    showLoading();

    const params = new URLSearchParams({ q: currentQuery, page: currentPage, size: 20, sort: currentSort });
    if (currentFilters.category) params.set('category', currentFilters.category);
    if (currentFilters.brand) params.set('brand', currentFilters.brand);
    if (currentFilters.minPrice) params.set('min_price', currentFilters.minPrice);
    if (currentFilters.maxPrice) params.set('max_price', currentFilters.maxPrice);
    if (currentFilters.minRating) params.set('min_rating', currentFilters.minRating);

    try {
        const [esRes, sqlRes] = await Promise.all([
            fetch(`${API}/api/search?${params}`).then(r => r.json()),
            fetch(`${API}/api/search-sql?q=${encodeURIComponent(currentQuery)}`).then(r => r.json()),
        ]);

        renderResults(esRes);
        renderFiltersFromAggs(esRes.aggregations);
        renderPagination(esRes.total);
        updateSpeedComparison(esRes, sqlRes);

    } catch (e) {
        console.error('Search error:', e);
        document.getElementById('productGrid').innerHTML =
            `<div class="empty-state"><span class="empty-icon">⚠️</span><p>Lỗi kết nối. Hãy chắc chắn Elasticsearch đang chạy!</p></div>`;
    }
}

// ===== RENDER RESULTS =====
function renderResults(data) {
    const grid = document.getElementById('productGrid');
    const countEl = document.getElementById('resultCount');
    const timeEl = document.getElementById('esTime');

    countEl.textContent = `${(data.total || 0).toLocaleString('vi-VN')} kết quả`;
    const timeMs = data.es_took_ms ?? data.took_ms ?? 0;
    timeEl.textContent = `⚡ ${timeMs}ms`;

    if (!data.hits.length) {
        grid.innerHTML = `<div class="empty-state"><span class="empty-icon">😔</span><p>Không tìm thấy kết quả phù hợp</p></div>`;
        return;
    }

    grid.innerHTML = data.hits.map((item, i) => {
        const hl = item._highlight || {};
        const name = hl.name ? hl.name[0] : escapeHtml(item.name);
        const desc = hl.description ? hl.description.join('... ') : escapeHtml((item.description || '').substring(0, 200));
        const specs = (item.specs || []).slice(0, 4);
        const stockClass = item.in_stock ? 'in-stock' : 'out-stock';
        const stockText = item.in_stock ? 'Còn hàng' : 'Hết hàng';

        return `
            <div class="product-card" style="animation-delay: ${i * 0.05}s">
                <div class="card-top">
                    <div>
                        <span class="card-category">${escapeHtml(item.category)}</span>
                        <span class="card-brand">${escapeHtml(item.brand)}</span>
                    </div>
                    <span class="card-stock ${stockClass}">${stockText}</span>
                </div>
                <div class="card-name">${name}</div>
                <div class="card-desc">${desc}</div>
                <div class="card-specs">
                    ${specs.map(s => `<span class="spec-tag">${escapeHtml(s)}</span>`).join('')}
                </div>
                <div class="card-bottom">
                    <span class="card-price">${formatPrice(item.price)}</span>
                    <div>
                        <span class="card-rating">${renderStars(item.rating)} ${item.rating}</span>
                        <span class="card-reviews">(${item.reviews_count} đánh giá)</span>
                    </div>
                </div>
                ${item._score ? `<div class="card-score">Score: ${item._score.toFixed(2)}</div>` : ''}
            </div>
        `;
    }).join('');
}

// ===== FILTERS =====
function setupFilters() {
    // Rating buttons
    document.querySelectorAll('.rating-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.rating-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const r = parseFloat(btn.dataset.rating);
            currentFilters.minRating = r > 0 ? r : null;
            currentPage = 1;
            performSearch();
        });
    });
    // Set "Tất cả" as default active
    document.querySelector('.rating-btn[data-rating="0"]')?.classList.add('active');

    // Reset filters button
    document.getElementById('resetFilters').addEventListener('click', () => {
        currentFilters = { category: null, brand: null, minPrice: null, maxPrice: null, minRating: null };
        document.querySelectorAll('.filter-item.active').forEach(el => el.classList.remove('active'));
        document.querySelectorAll('.price-btn.active').forEach(el => el.classList.remove('active'));
        document.querySelectorAll('.rating-btn').forEach(b => b.classList.remove('active'));
        document.querySelector('.rating-btn[data-rating="0"]')?.classList.add('active');
        currentPage = 1;
        performSearch();
    });

    // Toggle filter sections
    document.querySelectorAll('.filter-title[data-toggle]').forEach(title => {
        title.addEventListener('click', () => {
            const list = document.getElementById(title.dataset.toggle);
            const icon = title.querySelector('.toggle-icon');
            if (list) {
                list.style.display = list.style.display === 'none' ? '' : 'none';
                icon.style.transform = list.style.display === 'none' ? 'rotate(-90deg)' : '';
            }
        });
    });
}

function renderFiltersFromAggs(aggs) {
    if (!aggs) return;

    // Categories
    if (aggs.categories) {
        const container = document.getElementById('catList');
        container.innerHTML = aggs.categories.buckets.map(b => `
            <div class="filter-item ${currentFilters.category === b.key ? 'active' : ''}" data-filter="category" data-value="${escapeAttr(b.key)}">
                <span class="filter-check">${currentFilters.category === b.key ? '✓' : ''}</span>
                <span>${escapeHtml(b.key)}</span>
                <span class="filter-count">${b.doc_count}</span>
            </div>
        `).join('');
        container.querySelectorAll('.filter-item').forEach(el => {
            el.addEventListener('click', () => toggleFilter('category', el.dataset.value));
        });
    }

    // Brands
    if (aggs.brands) {
        const container = document.getElementById('brandList');
        container.innerHTML = aggs.brands.buckets.map(b => `
            <div class="filter-item ${currentFilters.brand === b.key ? 'active' : ''}" data-filter="brand" data-value="${escapeAttr(b.key)}">
                <span class="filter-check">${currentFilters.brand === b.key ? '✓' : ''}</span>
                <span>${escapeHtml(b.key)}</span>
                <span class="filter-count">${b.doc_count}</span>
            </div>
        `).join('');
        container.querySelectorAll('.filter-item').forEach(el => {
            el.addEventListener('click', () => toggleFilter('brand', el.dataset.value));
        });
    }

    // Price ranges
    if (aggs.price_ranges) {
        const container = document.getElementById('priceRangeButtons');
        const priceMap = {
            'Duoi 5 trieu': { min: null, max: 5000000, label: 'Dưới 5 triệu' },
            '5 - 10 trieu': { min: 5000000, max: 10000000, label: '5 - 10 triệu' },
            '10 - 20 trieu': { min: 10000000, max: 20000000, label: '10 - 20 triệu' },
            '20 - 50 trieu': { min: 20000000, max: 50000000, label: '20 - 50 triệu' },
            'Tren 50 trieu': { min: 50000000, max: null, label: 'Trên 50 triệu' },
        };
        container.innerHTML = aggs.price_ranges.buckets.map(b => {
            const isActive = priceMap[b.key] &&
                currentFilters.minPrice == priceMap[b.key].min &&
                currentFilters.maxPrice == priceMap[b.key].max;
            return `
                <button class="price-btn ${isActive ? 'active' : ''}" data-key="${b.key}">
                    ${priceMap[b.key] ? priceMap[b.key].label : b.key} (${b.doc_count})
                </button>
            `;
        }).join('');
        container.querySelectorAll('.price-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const key = btn.dataset.key;
                const range = priceMap[key];
                if (!range) return;
                const isActive = btn.classList.contains('active');
                document.querySelectorAll('.price-btn').forEach(b => b.classList.remove('active'));
                if (isActive) {
                    currentFilters.minPrice = null;
                    currentFilters.maxPrice = null;
                } else {
                    btn.classList.add('active');
                    currentFilters.minPrice = range.min;
                    currentFilters.maxPrice = range.max;
                }
                currentPage = 1;
                performSearch();
            });
        });
    }
}

function toggleFilter(type, value) {
    if (currentFilters[type] === value) {
        currentFilters[type] = null;
    } else {
        currentFilters[type] = value;
    }
    currentPage = 1;
    performSearch();
}

// ===== PAGINATION =====
function renderPagination(total) {
    const container = document.getElementById('pagination');
    const totalPages = Math.ceil(total / 20);
    if (totalPages <= 1) { container.innerHTML = ''; return; }

    let html = '';
    const maxShow = 7;
    let start = Math.max(1, currentPage - 3);
    let end = Math.min(totalPages, start + maxShow - 1);
    if (end - start < maxShow - 1) start = Math.max(1, end - maxShow + 1);

    if (currentPage > 1) html += `<button class="page-btn" data-page="${currentPage - 1}">‹</button>`;
    for (let i = start; i <= end; i++) {
        html += `<button class="page-btn ${i === currentPage ? 'active' : ''}" data-page="${i}">${i}</button>`;
    }
    if (currentPage < totalPages) html += `<button class="page-btn" data-page="${currentPage + 1}">›</button>`;

    container.innerHTML = html;
    container.querySelectorAll('.page-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            currentPage = parseInt(btn.dataset.page);
            performSearch();
            document.getElementById('resultsHeader').scrollIntoView({ behavior: 'smooth' });
        });
    });
}

// ===== SPEED COMPARISON =====
function updateSpeedComparison(esData, sqlData) {
    const esTime = esData.took_ms || esData.es_took_ms || 0;
    const sqlTime = sqlData.took_ms || 0;
    const maxTime = Math.max(esTime, sqlTime, 1);

    document.getElementById('esSpeed').textContent = `${esTime.toFixed(1)}ms`;
    document.getElementById('sqlSpeed').textContent = `${sqlTime.toFixed(1)}ms`;
    document.getElementById('esResults').textContent = `${esData.total} kết quả`;
    document.getElementById('sqlResults').textContent = `${sqlData.total} kết quả`;

    // Animate bars
    setTimeout(() => {
        document.getElementById('esBar').style.width = `${Math.max(5, (esTime / maxTime) * 100)}%`;
        document.getElementById('sqlBar').style.width = `${Math.max(5, (sqlTime / maxTime) * 100)}%`;
    }, 100);

    // Verdict
    const verdict = document.getElementById('speedVerdict');
    if (sqlTime > 0 && esTime > 0) {
        const ratio = (sqlTime / esTime).toFixed(1);
        if (ratio > 1) {
            verdict.textContent = `🚀 Elasticsearch nhanh hơn ${ratio}x so với SQL!`;
            verdict.style.background = 'rgba(0, 230, 118, 0.1)';
            verdict.style.color = 'var(--success)';
        } else {
            verdict.textContent = `⚡ Cả hai đều rất nhanh trên dataset này!`;
        }
    } else {
        verdict.textContent = '';
    }

    // Scroll to speed section on first search
    if (esTime > 0) {
        document.getElementById('speedSection').style.opacity = '1';
    }
}

// ===== HINT CHIPS =====
function setupHintChips() {
    document.querySelectorAll('.hint-chip').forEach(chip => {
        chip.addEventListener('click', () => {
            const q = chip.dataset.query;
            document.getElementById('searchInput').value = q;
            document.getElementById('clearBtn').classList.add('visible');
            currentQuery = q;
            currentPage = 1;
            performSearch();
        });
    });
}

// ===== HELPERS =====
function showLoading() {
    document.getElementById('productGrid').innerHTML = `<div class="loading-spinner"><div class="spinner"></div></div>`;
}

function showEmptyState() {
    document.getElementById('resultCount').textContent = 'Nhập từ khóa để tìm kiếm';
    document.getElementById('esTime').textContent = '';
    document.getElementById('productGrid').innerHTML = document.querySelector('.empty-state')
        ? '' : `<div class="empty-state"><span class="empty-icon">🔍</span><p>Hãy nhập từ khóa để bắt đầu!</p></div>`;
    document.getElementById('pagination').innerHTML = '';
    // Reset speed
    document.getElementById('esBar').style.width = '0';
    document.getElementById('sqlBar').style.width = '0';
    document.getElementById('esSpeed').textContent = '—';
    document.getElementById('sqlSpeed').textContent = '—';
    document.getElementById('speedVerdict').textContent = '';
    // Reload empty state with chips
    location.reload();
}

function formatPrice(price) {
    return new Intl.NumberFormat('vi-VN').format(price) + 'đ';
}

function renderStars(rating) {
    const full = Math.floor(rating);
    const half = rating % 1 >= 0.5 ? 1 : 0;
    return '★'.repeat(full) + (half ? '½' : '') + '☆'.repeat(5 - full - half);
}

function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function escapeAttr(str) {
    if (!str) return '';
    return str.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}
