/**
 * Shared navigation component for all dashboard pages
 */

function getCurrentPage() {
  const path = window.location.pathname;
  if (path.includes('index.html') || path.endsWith('/dashboard') || path.endsWith('/dashboard/') || path === '/') {
    return 'realtime';
  } else if (path.includes('second.html') || path.includes('overview')) {
    return 'overview';
  } else if (path.includes('bus.html') || path.includes('buses')) {
    return 'buses';
  }
  return 'realtime';
}

function renderNavigation() {
  // Skip if navigation already rendered
  if (document.querySelector('.navbar')) {
    return;
  }
  
  const currentPage = getCurrentPage();
  const navHTML = `
    <nav class="navbar navbar-expand-lg navbar-light bg-white shadow-sm sticky-top">
      <div class="container-fluid">
        <a class="navbar-brand fw-bold" href="/dashboard/index.html">
          🚌 Smart Bus Dashboard
        </a>
        <div class="d-flex align-items-center">
          <span class="status me-3" id="globalStatus">🟢 En ligne</span>
          <button class="btn btn-outline-primary me-2" onclick="location.reload()">
            <i class="bi bi-arrow-clockwise"></i> Actualiser
          </button>
        </div>
      </div>
    </nav>
  `;
  
  // Insert navigation at the beginning of body
  document.body.insertAdjacentHTML('afterbegin', navHTML);
  
  // Add sidebar wrapper if not already present
  if (!document.querySelector('.sidebar')) {
    // Get existing main content - preserve .main-content divs
    const mainContent = document.querySelector('.main-content');
    const existingHTML = mainContent ? mainContent.outerHTML : document.body.innerHTML;
    
    // Create wrapper structure
    const wrapper = document.createElement('div');
    wrapper.className = 'container-fluid';
    wrapper.innerHTML = `
      <div class="row">
        <aside class="col-md-3 col-lg-2 sidebar">
          <h5>Navigation</h5>
          <nav class="nav flex-column">
            <a href="/dashboard/index.html" class="nav-link ${currentPage === 'realtime' ? 'active' : ''}">
              <i class="bi bi-speedometer2 me-2"></i>Temps réel
            </a>
            <a href="/dashboard/second.html" class="nav-link ${currentPage === 'overview' ? 'active' : ''}">
              <i class="bi bi-graph-up me-2"></i>Vue d'ensemble
            </a>
            <a href="/dashboard/bus.html" class="nav-link ${currentPage === 'buses' ? 'active' : ''}">
              <i class="bi bi-bus-front me-2"></i>Gestion des Bus
            </a>
          </nav>
        </aside>
        <main class="col-md-9 col-lg-10">
          ${existingHTML}
        </main>
      </div>
    `;
    
    // Replace body content (keeping nav)
    const nav = document.querySelector('.navbar');
    document.body.innerHTML = '';
    if (nav) {
      document.body.appendChild(nav);
    }
    document.body.appendChild(wrapper);
  }
  
  // Update active nav link
  setTimeout(() => {
    document.querySelectorAll('.sidebar .nav-link').forEach(link => {
      link.classList.remove('active');
      const href = link.getAttribute('href');
      if ((currentPage === 'realtime' && href.includes('index.html')) ||
          (currentPage === 'overview' && href.includes('second.html')) ||
          (currentPage === 'buses' && href.includes('bus.html'))) {
        link.classList.add('active');
      }
    });
  }, 100);
  
  // Check global status
  checkGlobalStatus();
}

async function checkGlobalStatus() {
  try {
    const response = await fetch('/api/health');
    if (response.ok) {
      const statusEl = document.getElementById('globalStatus');
      if (statusEl) {
        statusEl.textContent = '🟢 En ligne';
        statusEl.className = 'status online me-3';
      }
    }
  } catch (error) {
    const statusEl = document.getElementById('globalStatus');
    if (statusEl) {
      statusEl.textContent = '🔴 Hors ligne';
      statusEl.className = 'status offline me-3';
    }
  }
}

// Auto-render on load
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', renderNavigation);
} else {
  renderNavigation();
}

