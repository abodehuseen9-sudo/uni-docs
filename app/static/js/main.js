/**
 * main.js — Sidebar toggle, toasts, modals, dropdowns, search, misc UX.
 */
(function () {
  'use strict';

  // ----------------------------------------------------------------
  // Sidebar collapse / expand
  // ----------------------------------------------------------------
  function initSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const toggleBtn = document.getElementById('sidebar-toggle');
    if (!sidebar || !toggleBtn) return;

    const SIDEBAR_KEY = 'sidebar-collapsed';
    const isCollapsed = localStorage.getItem(SIDEBAR_KEY) === 'true';
    if (isCollapsed) sidebar.classList.add('collapsed');

    toggleBtn.addEventListener('click', function () {
      sidebar.classList.toggle('collapsed');
      localStorage.setItem(SIDEBAR_KEY, sidebar.classList.contains('collapsed'));
    });

    // Mobile overlay open/close
    const mobileToggle = document.getElementById('mobile-sidebar-toggle');
    if (mobileToggle) {
      mobileToggle.addEventListener('click', function () {
        sidebar.classList.toggle('open');
      });
    }

    // Close sidebar on outside click (mobile)
    document.addEventListener('click', function (e) {
      if (window.innerWidth <= 1024
          && sidebar.classList.contains('open')
          && !sidebar.contains(e.target)
          && !mobileToggle.contains(e.target)) {
        sidebar.classList.remove('open');
      }
    });
  }

  // ----------------------------------------------------------------
  // Toast notifications
  // ----------------------------------------------------------------
  function showToast(message, type) {
    type = type || 'info';
    const icons = {
      success: 'bi-check-circle-fill',
      danger:  'bi-x-circle-fill',
      warning: 'bi-exclamation-triangle-fill',
      info:    'bi-info-circle-fill',
    };
    const icon = icons[type] || icons.info;

    let container = document.getElementById('toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'toast-container';
      container.className = 'toast-container';
      document.body.appendChild(container);
    }

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
      <span class="toast-icon text-${type === 'danger' ? 'danger' : type}">
        <i class="bi ${icon}"></i>
      </span>
      <div class="toast-body">${message}</div>
      <button class="toast-close" onclick="this.closest('.toast').remove()">
        <i class="bi bi-x"></i>
      </button>`;

    container.appendChild(toast);

    setTimeout(function () {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(20px)';
      toast.style.transition = '0.3s ease';
      setTimeout(function () { toast.remove(); }, 300);
    }, 4500);
  }

  window.showToast = showToast;

  // Auto-show flash messages rendered by server as hidden data
  function initFlashMessages() {
    const flashData = document.querySelectorAll('[data-flash]');
    flashData.forEach(function (el) {
      showToast(el.dataset.message, el.dataset.category || 'info');
    });
  }

  // ----------------------------------------------------------------
  // Dropdowns (user avatar menu, etc.)
  // ----------------------------------------------------------------
  function initDropdowns() {
    document.addEventListener('click', function (e) {
      const trigger = e.target.closest('[data-dropdown]');

      // Close all open dropdowns first
      document.querySelectorAll('.dropdown-menu-custom.visible').forEach(function (m) {
        if (!trigger || m !== document.getElementById(trigger.dataset.dropdown)) {
          m.classList.remove('visible');
          m.style.display = 'none';
        }
      });

      if (trigger) {
        const menuId = trigger.dataset.dropdown;
        const menu = document.getElementById(menuId);
        if (!menu) return;
        const isVisible = menu.classList.contains('visible');
        if (isVisible) {
          menu.classList.remove('visible');
          menu.style.display = 'none';
        } else {
          menu.style.display = 'block';
          menu.classList.add('visible');
        }
      }
    });
  }

  // ----------------------------------------------------------------
  // Drag-and-drop file upload
  // ----------------------------------------------------------------
  function initDropzones() {
    document.querySelectorAll('.dropzone').forEach(function (zone) {
      const input = zone.querySelector('input[type="file"]');
      if (!input) return;

      zone.addEventListener('click', function () { input.click(); });

      zone.addEventListener('dragover', function (e) {
        e.preventDefault();
        zone.classList.add('drag-over');
      });

      zone.addEventListener('dragleave', function () {
        zone.classList.remove('drag-over');
      });

      zone.addEventListener('drop', function (e) {
        e.preventDefault();
        zone.classList.remove('drag-over');
        if (e.dataTransfer.files.length) {
          input.files = e.dataTransfer.files;
          const evt = new Event('change', { bubbles: true });
          input.dispatchEvent(evt);
          const titleEl = zone.querySelector('.dropzone-title');
          if (titleEl) titleEl.textContent = e.dataTransfer.files[0].name;
        }
      });

      input.addEventListener('change', function () {
        if (input.files.length) {
          const titleEl = zone.querySelector('.dropzone-title');
          if (titleEl) titleEl.textContent = input.files[0].name;
        }
      });
    });
  }

  // ----------------------------------------------------------------
  // Confirm-delete dialogs
  // ----------------------------------------------------------------
  function initDeleteConfirm() {
    document.querySelectorAll('[data-confirm]').forEach(function (btn) {
      btn.addEventListener('click', function (e) {
        if (!confirm(btn.dataset.confirm || 'Are you sure?')) {
          e.preventDefault();
        }
      });
    });
  }

  // ----------------------------------------------------------------
  // Auto-submit search form on change
  // ----------------------------------------------------------------
  function initAutoSubmitSearch() {
    const searchInputs = document.querySelectorAll('[data-auto-submit]');
    searchInputs.forEach(function (input) {
      let timer;
      input.addEventListener('input', function () {
        clearTimeout(timer);
        timer = setTimeout(function () {
          input.closest('form').submit();
        }, 400);
      });
    });
  }

  // ----------------------------------------------------------------
  // Tooltips (simple title-based)
  // ----------------------------------------------------------------
  function initTooltips() {
    // Bootstrap 5 tooltips
    if (typeof bootstrap !== 'undefined' && bootstrap.Tooltip) {
      document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (el) {
        new bootstrap.Tooltip(el);
      });
    }
  }

  // ----------------------------------------------------------------
  // Live preview: copy input values into preview elements
  // ----------------------------------------------------------------
  function initLivePreview() {
    document.querySelectorAll('[data-preview-src]').forEach(function (input) {
      const targetId = input.dataset.previewSrc;
      const target = document.getElementById(targetId);
      if (!target) return;
      function update() { target.textContent = input.value || target.dataset.placeholder || ''; }
      input.addEventListener('input', update);
      update();
    });
  }

  // ----------------------------------------------------------------
  // Modals (Bootstrap & fallback)
  // ----------------------------------------------------------------
  function initModals() {
    document.addEventListener('click', function (e) {
      const openBtn = e.target.closest('[data-bs-toggle="modal"]');
      if (openBtn) {
        const targetSelector = openBtn.getAttribute('data-bs-target');
        const modal = document.querySelector(targetSelector);
        if (modal) {
          modal.classList.add('show');
          modal.style.display = 'block';
          modal.removeAttribute('aria-hidden');
          modal.setAttribute('aria-modal', 'true');
          document.body.classList.add('modal-open');

          let backdrop = document.querySelector('.modal-backdrop');
          if (!backdrop) {
            backdrop = document.createElement('div');
            backdrop.className = 'modal-backdrop fade show';
            document.body.appendChild(backdrop);
          }
        }
      }

      const closeBtn = e.target.closest('[data-bs-dismiss="modal"]');
      if (closeBtn) {
        const modal = closeBtn.closest('.modal');
        if (modal) {
          modal.classList.remove('show');
          modal.style.display = 'none';
          modal.setAttribute('aria-hidden', 'true');
          modal.removeAttribute('aria-modal');
          document.body.classList.remove('modal-open');
          const backdrop = document.querySelector('.modal-backdrop');
          if (backdrop) backdrop.remove();
        }
      }
    });
  }

  // ----------------------------------------------------------------
  // Init all on DOM ready
  // ----------------------------------------------------------------
  document.addEventListener('DOMContentLoaded', function () {
    initSidebar();
    initFlashMessages();
    initDropdowns();
    initModals();
    initDropzones();
    initDeleteConfirm();
    initAutoSubmitSearch();
    initTooltips();
    initLivePreview();
  });
})();
