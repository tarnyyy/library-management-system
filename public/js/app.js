// LibraryFlow - Modern Interactive JavaScript with Theme Support
// Updated: Form validation fixed - no more constant error messages

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});


// Main initialization function
function initializeApp() {
    setupAlertAnimations();
    setupScrollAnimations();
    setupCardHoverEffects();
    setupSearchEnhancements();
    setupFormValidation();
    setupTooltipsAndPopovers();
    setupLoanStatusUpdates();
    setupProgressiveEnhancements();
    setupNavbarScrollEffect();
    setupModernInteractions();
}

// Enhanced alert system with animations
function setupAlertAnimations() {
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach((alert, index) => {
        // Add staggered animation delay
        alert.style.animationDelay = `${index * 0.1}s`;
        
        // Auto-hide success alerts after 6 seconds
        if (alert.classList.contains('alert-success')) {
            setTimeout(() => {
                alert.style.transform = 'translateX(100%)';
                alert.style.opacity = '0';
                setTimeout(() => {
                    const bsAlert = new bootstrap.Alert(alert);
                    if (bsAlert) bsAlert.close();
                }, 300);
            }, 6000);
        }
        
        // Add click to dismiss functionality
        alert.addEventListener('click', function() {
            if (!this.querySelector('.btn-close')) {
                this.style.transform = 'translateY(-100%)';
                this.style.opacity = '0';
                setTimeout(() => {
                    const bsAlert = new bootstrap.Alert(this);
                    if (bsAlert) bsAlert.close();
                }, 300);
            }
        });
    });
}

// Scroll-based animations
function setupScrollAnimations() {
    const observerOptions = {
        root: null,
        rootMargin: '0px',
        threshold: 0.1
    };
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate-in');
            }
        });
    }, observerOptions);
    
    // Observe all cards and major elements
    const elementsToAnimate = document.querySelectorAll('.card, .feature-badge, .btn-lg');
    elementsToAnimate.forEach(el => {
        observer.observe(el);
    });
}

// Enhanced card hover effects
function setupCardHoverEffects() {
    const cards = document.querySelectorAll('.stats-card');
    cards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-8px) scale(1.02)';
            this.style.transition = 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0) scale(1)';
        });
    });
}

// Enhanced search functionality with real-time search
function setupSearchEnhancements() {
    const searchInputs = document.querySelectorAll('input[type="search"], .search-input');
    
    searchInputs.forEach(input => {
        // Add search icon and clear button
        const wrapper = createSearchWrapper(input);
        
        let searchTimeout;
        input.addEventListener('input', function(e) {
            const query = e.target.value;
            
            // Show/hide clear button
            const clearButton = wrapper.querySelector('.search-clear');
            if (clearButton) {
                clearButton.style.opacity = query ? '1' : '0';
            }
            
            // Debounced search
            clearTimeout(searchTimeout);
            searchTimeout = setTimeout(() => {
                performRealTimeSearch(query, input);
            }, 300);
        });
        
        // Add keyboard shortcuts
        input.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                this.blur();
            }
        });
    });
}

function createSearchWrapper(input) {
    const wrapper = document.createElement('div');
    wrapper.className = 'search-wrapper position-relative';
    
    // Wrap the input
    input.parentNode.insertBefore(wrapper, input);
    wrapper.appendChild(input);
    
    // Add search icon
    const searchIcon = document.createElement('i');
    searchIcon.className = 'fas fa-search search-icon';
    wrapper.appendChild(searchIcon);
    
    // Add clear button
    const clearButton = document.createElement('button');
    clearButton.className = 'btn search-clear';
    clearButton.innerHTML = '<i class="fas fa-times"></i>';
    clearButton.style.opacity = '0';
    clearButton.addEventListener('click', () => {
        input.value = '';
        input.dispatchEvent(new Event('input'));
        input.focus();
    });
    wrapper.appendChild(clearButton);
    
    return wrapper;
}

function performRealTimeSearch(query, input) {
    // Show loading indicator
    const wrapper = input.parentNode;
    const loadingIndicator = wrapper.querySelector('.search-loading') || createLoadingIndicator(wrapper);
    loadingIndicator.style.display = 'block';
    
    // Simulate search delay for demo
    setTimeout(() => {
        loadingIndicator.style.display = 'none';
        // In a real app, this would make an AJAX request
        console.log('Searching for:', query);
    }, 500);
}

function createLoadingIndicator(wrapper) {
    const indicator = document.createElement('div');
    indicator.className = 'search-loading';
    indicator.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
    wrapper.appendChild(indicator);
    return indicator;
}

// Modern form validation with real-time feedback
// Enhanced form validation with real-time feedback
function setupFormValidation() {
    const forms = document.querySelectorAll('.needs-validation');
    
    forms.forEach(form => {
        let formSubmitted = false;
        const inputs = form.querySelectorAll('input, select, textarea');
        
        inputs.forEach(input => {
            // Only validate after form has been submitted once or user has started interacting
            input.addEventListener('blur', () => {
                if (formSubmitted || input.dataset.touched) {
                    validateInput(input);
                }
            });
            
            input.addEventListener('input', () => {
                input.dataset.touched = 'true';
                if (formSubmitted || input.classList.contains('is-invalid')) {
                    validateInput(input);
                }
            });
            
            // Add modern styling only if not already present
            if (!input.classList.contains('form-control')) {
                input.classList.add('form-control');
            }
        });
        
        // Enhanced form submission
        form.addEventListener('submit', (e) => {
            formSubmitted = true;
            let isValid = true;
            
            inputs.forEach(input => {
                if (!validateInput(input)) {
                    isValid = false;
                }
            });
            
            if (!isValid) {
                e.preventDefault();
                e.stopPropagation();
                
                // Focus first invalid input
                const firstInvalid = form.querySelector('.is-invalid');
                if (firstInvalid) {
                    firstInvalid.focus();
                    firstInvalid.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
                
                showNotification('Please correct the highlighted fields', 'error');
            } else {
                // Add loading state to submit button
                const submitBtn = form.querySelector('button[type="submit"]');
                if (submitBtn) {
                    submitBtn.classList.add('loading');
                    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing...';
                }
            }
        });
    });
}

function validateInput(input) {
    const value = input.value.trim();
    let isValid = true;
    let errorMessage = '';
    
    // Required validation
    if (input.hasAttribute('required') && !value) {
        isValid = false;
        errorMessage = 'This field is required';
    }
    
    // Email validation
    if (input.type === 'email' && value) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(value)) {
            isValid = false;
            errorMessage = 'Please enter a valid email address';
        }
    }
    
    // Password validation
    if (input.type === 'password' && value) {
        if (value.length < 8) {
            isValid = false;
            errorMessage = 'Password must be at least 8 characters long';
        }
    }
    
    // Update input styling
    input.classList.remove('is-valid', 'is-invalid');
    input.classList.add(isValid ? 'is-valid' : 'is-invalid');
    
    // Show/hide error message
    let feedback = input.parentElement.querySelector('.invalid-feedback');
    if (!feedback) {
        feedback = document.createElement('div');
        feedback.className = 'invalid-feedback';
        input.parentElement.appendChild(feedback);
    }
    
    feedback.textContent = errorMessage;
    feedback.style.display = isValid ? 'none' : 'block';
    
    return isValid;
}

// Modern notification system
function showNotification(message, type = 'info', duration = 5000) {
    const notification = createNotification(message, type);
    const container = getNotificationContainer();
    
    container.appendChild(notification);
    
    // Animate in
    requestAnimationFrame(() => {
        notification.classList.add('show');
    });
    
    // Auto-hide
    setTimeout(() => {
        hideNotification(notification);
    }, duration);
    
    return notification;
}

function createNotification(message, type) {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    
    const icons = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };
    
    notification.innerHTML = `
        <div class="notification-content">
            <i class="fas ${icons[type] || icons.info}"></i>
            <span>${message}</span>
        </div>
        <button class="notification-close">
            <i class="fas fa-times"></i>
        </button>
    `;
    
    // Add close functionality
    notification.querySelector('.notification-close').addEventListener('click', () => {
        hideNotification(notification);
    });
    
    return notification;
}

function hideNotification(notification) {
    notification.classList.add('hide');
    setTimeout(() => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    }, 300);
}

function getNotificationContainer() {
    let container = document.querySelector('.notification-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'notification-container';
        document.body.appendChild(container);
    }
    return container;
}
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            // Add loading state to submit button
            const submitBtn = this.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.classList.add('loading');
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
            }
            
            if (!form.checkValidity()) {
                e.preventDefault();
                e.stopPropagation();
                
                // Reset button state
                if (submitBtn) {
                    submitBtn.classList.remove('loading');
                    submitBtn.innerHTML = submitBtn.dataset.originalText || 'Submit';
                }
            }
            form.classList.add('was-validated');
        });
        
        // Store original button text
        const submitBtn = form.querySelector('button[type="submit"]');
        if (submitBtn) {
            submitBtn.dataset.originalText = submitBtn.innerHTML;
        }
    });
}

// Enhanced tooltips and popovers
function setupTooltipsAndPopovers() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl, {
            trigger: 'hover focus',
            animation: true,
            delay: { show: 200, hide: 100 }
        });
    });

    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl, {
            trigger: 'click',
            animation: true,
            html: true
        });
    });
}
});

// Enhanced loan status updates
function setupLoanStatusUpdates() {
    updateLoanStatuses();
    // Update every minute
    setInterval(updateLoanStatuses, 60000);
}

// Progressive enhancement features
function setupProgressiveEnhancements() {
    // Add smooth scrolling
    const links = document.querySelectorAll('a[href^="#"]');
    links.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Add keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + K for search
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            const searchInput = document.querySelector('input[type="search"], input[name="search"]');
            if (searchInput) {
                searchInput.focus();
            }
        }
        
        // Ctrl/Cmd + Shift + T for theme toggle
        if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 'T') {
            e.preventDefault();
            const themeToggle = document.getElementById('themeToggle');
            if (themeToggle) {
                themeToggle.click();
            }
        }
    });
    
    // Add floating back to top button
    createFloatingBackToTop();
    
    // Add loading states to navigation
    setupNavigationLoading();
}

// Create floating back to top button
function createFloatingBackToTop() {
    const backToTop = document.createElement('div');
    backToTop.className = 'floating-element';
    backToTop.innerHTML = '<i class="fas fa-arrow-up"></i>';
    backToTop.style.display = 'none';
    backToTop.title = 'Back to top';
    
    backToTop.addEventListener('click', function() {
        window.scrollTo({
            top: 0,
            behavior: 'smooth'
        });
    });
    
    document.body.appendChild(backToTop);
    
    // Show/hide on scroll
    window.addEventListener('scroll', function() {
        if (window.pageYOffset > 300) {
            backToTop.style.display = 'flex';
        } else {
            backToTop.style.display = 'none';
        }
    });
}

// Setup navigation loading states
function setupNavigationLoading() {
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        link.addEventListener('click', function() {
            // Don't add loading to dropdown toggles or external links
            if (!this.hasAttribute('data-bs-toggle') && !this.href.includes('#')) {
                this.classList.add('loading');
                const originalHTML = this.innerHTML;
                this.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading...';
                
                // Reset after 3 seconds (fallback)
                setTimeout(() => {
                    this.classList.remove('loading');
                    this.innerHTML = originalHTML;
                }, 3000);
            }
        });
    });
}

// Enhanced loan status updates
function updateLoanStatuses() {
    const loanItems = document.querySelectorAll('[data-due-date]');
    const now = new Date();
    
    loanItems.forEach(item => {
        const dueDate = new Date(item.dataset.dueDate);
        const daysDiff = daysBetween(now, dueDate);
        
        // Clear existing classes
        item.classList.remove('loan-status-overdue', 'loan-status-due-soon', 'loan-status-active');
        
        if (dueDate < now) {
            item.classList.add('loan-status-overdue');
            const statusText = item.querySelector('.status-text');
            if (statusText) statusText.textContent = `${daysDiff} days overdue`;
        } else if (daysDiff <= 3) {
            item.classList.add('loan-status-due-soon');
            const statusText = item.querySelector('.status-text');
            if (statusText) statusText.textContent = `Due in ${daysDiff} days`;
        } else {
            item.classList.add('loan-status-active');
        }
    });
}

// Utility functions
function formatDate(dateString) {
    const options = { year: 'numeric', month: 'short', day: 'numeric' };
    return new Date(dateString).toLocaleDateString(undefined, options);
}

function daysBetween(date1, date2) {
    const oneDay = 24 * 60 * 60 * 1000;
    const firstDate = new Date(date1);
    const secondDate = new Date(date2);
    return Math.round(Math.abs((firstDate - secondDate) / oneDay));
}

// Utility functions
const Utils = {
    // Show loading spinner
    showLoading: function(element) {
        element.innerHTML = '<div class="text-center"><div class="spinner-border" role="status"><span class="visually-hidden">Loading...</span></div></div>';
    },
    
    // Show error message
    showError: function(message) {
        const alertDiv = document.createElement('div');
        alertDiv.className = 'alert alert-danger alert-dismissible fade show';
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        const container = document.querySelector('.container');
        container.insertBefore(alertDiv, container.firstChild);
    },
    
    // Show success message
    showSuccess: function(message) {
        const alertDiv = document.createElement('div');
        alertDiv.className = 'alert alert-success alert-dismissible fade show';
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        const container = document.querySelector('.container');
        container.insertBefore(alertDiv, container.firstChild);
    }
};

// Modern navbar scroll effect
function setupNavbarScrollEffect() {
    const navbar = document.querySelector('.navbar');
    if (!navbar) return;
    
    let lastScrollY = window.scrollY;
    
    window.addEventListener('scroll', () => {
        const currentScrollY = window.scrollY;
        
        // Add/remove scrolled class for styling
        if (currentScrollY > 100) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
        
        // Hide navbar on scroll down, show on scroll up
        if (currentScrollY > lastScrollY && currentScrollY > 200) {
            navbar.style.transform = 'translateY(-100%)';
        } else {
            navbar.style.transform = 'translateY(0)';
        }
        
        lastScrollY = currentScrollY;
    });
}

// Modern interactive enhancements
// Modern interaction enhancements
function setupModernInteractions() {
    setupKeyboardShortcuts();
    setupRippleEffects();
    setupParallaxEffects();
    setupLazyLoading();
    setupSmoothScrolling();
    setupDragAndDrop();
    setupInfiniteScroll();
    setupQuickActions();
}

// Global keyboard shortcuts
function setupKeyboardShortcuts() {
    document.addEventListener('keydown', (e) => {
        // Theme toggle: Ctrl/Cmd + Shift + T
        if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key.toLowerCase() === 't') {
            e.preventDefault();
            const themeToggle = document.getElementById('themeToggle');
            if (themeToggle) themeToggle.click();
        }
        
        // Search focus: Ctrl/Cmd + K
        if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
            e.preventDefault();
            const searchInput = document.querySelector('input[type="search"], .search-input');
            if (searchInput) {
                searchInput.focus();
                searchInput.select();
            }
        }
        
        // Quick navigation: Alt + Number
        if (e.altKey && e.key >= '1' && e.key <= '9') {
            e.preventDefault();
            const navLinks = document.querySelectorAll('.nav-link');
            const index = parseInt(e.key) - 1;
            if (navLinks[index]) {
                navLinks[index].click();
            }
        }
        
        // Escape key to close modals or clear search
        if (e.key === 'Escape') {
            const activeModal = document.querySelector('.modal.show');
            if (activeModal) {
                const modal = bootstrap.Modal.getInstance(activeModal);
                if (modal) modal.hide();
            } else {
                const searchInputs = document.querySelectorAll('input[type="search"], .search-input');
                searchInputs.forEach(input => {
                    if (input.value) {
                        input.value = '';
                        input.dispatchEvent(new Event('input'));
                    }
                    input.blur();
                });
            }
        }
    });
    
    // Show keyboard shortcuts hint on first load
    if (!localStorage.getItem('shortcuts-shown')) {
        setTimeout(() => {
            showNotification('💡 Tip: Use Ctrl+K to search, Ctrl+Shift+T to toggle theme!', 'info', 8000);
            localStorage.setItem('shortcuts-shown', 'true');
        }, 3000);
    }
}

// Ripple effect for buttons
function setupRippleEffects() {
    document.addEventListener('click', (e) => {
        if (e.target.classList.contains('btn-modern') || e.target.closest('.btn-modern')) {
            const button = e.target.classList.contains('btn-modern') ? e.target : e.target.closest('.btn-modern');
            createRipple(e, button);
        }
    });
}

function createRipple(e, element) {
    const rect = element.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const x = e.clientX - rect.left - size / 2;
    const y = e.clientY - rect.top - size / 2;
    
    const ripple = document.createElement('span');
    ripple.classList.add('ripple');
    ripple.style.width = ripple.style.height = size + 'px';
    ripple.style.left = x + 'px';
    ripple.style.top = y + 'px';
    
    element.appendChild(ripple);
    
    setTimeout(() => {
        ripple.remove();
    }, 600);
}

// Parallax effects for enhanced visual appeal
function setupParallaxEffects() {
    const parallaxElements = document.querySelectorAll('.parallax-element, .stats-card');
    
    if (parallaxElements.length === 0) return;
    
    let ticking = false;
    
    function updateParallax() {
        const scrolled = window.pageYOffset;
        
        parallaxElements.forEach((element, index) => {
            const rate = scrolled * -0.5;
            const yPos = rate * (index + 1) * 0.1;
            
            if (element.style.transform) {
                element.style.transform += ` translateY(${yPos}px)`;
            } else {
                element.style.transform = `translateY(${yPos}px)`;
            }
        });
        
        ticking = false;
    }
    
    function requestTick() {
        if (!ticking) {
            requestAnimationFrame(updateParallax);
            ticking = true;
        }
    }
    
    window.addEventListener('scroll', requestTick);
}

// Lazy loading for images and content
function setupLazyLoading() {
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.classList.remove('lazy');
                    imageObserver.unobserve(img);
                }
            });
        });
        
        document.querySelectorAll('img[data-src]').forEach(img => {
            imageObserver.observe(img);
        });
    }
}

// Smooth scrolling for anchor links
function setupSmoothScrolling() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const targetId = this.getAttribute('href');
            const targetElement = document.querySelector(targetId);
            
            if (targetElement) {
                e.preventDefault();
                targetElement.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}

// Drag and drop functionality for file uploads
function setupDragAndDrop() {
    const fileInputs = document.querySelectorAll('input[type="file"]');
    
    fileInputs.forEach(input => {
        const dropZone = createDropZone(input);
        
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, preventDefaults, false);
        });
        
        ['dragenter', 'dragover'].forEach(eventName => {
            dropZone.addEventListener(eventName, () => dropZone.classList.add('drag-over'), false);
        });
        
        ['dragleave', 'drop'].forEach(eventName => {
            dropZone.addEventListener(eventName, () => dropZone.classList.remove('drag-over'), false);
        });
        
        dropZone.addEventListener('drop', (e) => handleDrop(e, input), false);
    });
}

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

function createDropZone(input) {
    const dropZone = document.createElement('div');
    dropZone.className = 'drop-zone';
    dropZone.innerHTML = `
        <div class="drop-zone-content">
            <i class="fas fa-cloud-upload-alt fa-2x mb-2"></i>
            <p>Drag & drop files here or click to browse</p>
        </div>
    `;
    
    input.parentNode.insertBefore(dropZone, input);
    dropZone.appendChild(input);
    
    dropZone.addEventListener('click', () => input.click());
    
    return dropZone;
}

function handleDrop(e, input) {
    const files = e.dataTransfer.files;
    input.files = files;
    
    showNotification(`${files.length} file(s) selected`, 'success');
    
    // Dispatch change event
    input.dispatchEvent(new Event('change', { bubbles: true }));
}

// Infinite scroll for large lists
function setupInfiniteScroll() {
    const scrollContainers = document.querySelectorAll('.infinite-scroll');
    
    scrollContainers.forEach(container => {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    loadMoreContent(container);
                }
            });
        }, {
            rootMargin: '100px'
        });
        
        const sentinel = document.createElement('div');
        sentinel.className = 'scroll-sentinel';
        container.appendChild(sentinel);
        observer.observe(sentinel);
    });
}

function loadMoreContent(container) {
    const loadingIndicator = container.querySelector('.loading-more');
    if (loadingIndicator && loadingIndicator.style.display !== 'none') return;
    
    if (!loadingIndicator) {
        const loading = document.createElement('div');
        loading.className = 'loading-more text-center py-3';
        loading.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Loading more...';
        container.appendChild(loading);
    } else {
        loadingIndicator.style.display = 'block';
    }
    
    // Simulate loading delay
    setTimeout(() => {
        const loadingEl = container.querySelector('.loading-more');
        if (loadingEl) loadingEl.style.display = 'none';
        console.log('Loading more content...');
    }, 1000);
}

// Quick actions and shortcuts
function setupQuickActions() {
    // Add floating action button for common actions
    if (document.querySelector('.admin-dashboard, .books-page')) {
        const fab = createFloatingActionButton();
        document.body.appendChild(fab);
    }
    
    // Quick search from anywhere
    const quickSearchShortcut = document.createElement('div');
    quickSearchShortcut.className = 'quick-search-shortcut d-none';
    quickSearchShortcut.innerHTML = `
        <div class="card p-3">
            <input type="search" class="form-control" placeholder="Quick search...">
            <small class="text-muted mt-1">Press Escape to close</small>
        </div>
    `;
    document.body.appendChild(quickSearchShortcut);
}

function createFloatingActionButton() {
    const fab = document.createElement('button');
    fab.className = 'fab tooltip-modern';
    fab.setAttribute('data-tooltip', 'Quick Actions');
    fab.innerHTML = '<i class="fas fa-plus"></i>';
    
    fab.addEventListener('click', () => {
        showQuickActionsMenu(fab);
    });
    
    return fab;
}

function showQuickActionsMenu(fab) {
    const existingMenu = document.querySelector('.quick-actions-menu');
    if (existingMenu) {
        existingMenu.remove();
        return;
    }
    
    const menu = document.createElement('div');
    menu.className = 'quick-actions-menu';
    
    const actions = [
        { icon: 'fa-plus', label: 'Add Book', href: '/admin/books/add' },
        { icon: 'fa-users', label: 'Manage Users', href: '/admin/users' },
        { icon: 'fa-chart-bar', label: 'Analytics', href: '/admin/dashboard' },
        { icon: 'fa-cog', label: 'Settings', href: '/admin/settings' }
    ];
    
    menu.innerHTML = actions.map(action => `
        <a href="${action.href}" class="quick-action-item">
            <i class="fas ${action.icon}"></i>
            <span>${action.label}</span>
        </a>
    `).join('');
    
    document.body.appendChild(menu);
    
    // Position menu above FAB
    const fabRect = fab.getBoundingClientRect();
    menu.style.position = 'fixed';
    menu.style.bottom = '6rem';
    menu.style.right = '2rem';
    
    // Close menu when clicking outside
    setTimeout(() => {
        document.addEventListener('click', function closeMenu(e) {
            if (!menu.contains(e.target) && e.target !== fab) {
                menu.remove();
                document.removeEventListener('click', closeMenu);
            }
        });
    }, 100);
}

function setupModernInteractions() {
    // Add ripple effect to buttons
    addRippleEffect();
    
    // Setup parallax scrolling for hero sections
    setupParallaxScrolling();
    
    // Add typewriter effect to headings
    setupTypewriterEffect();
    
    // Setup modern loading states
    setupModernLoadingStates();
    
    // Add particle effects
    setupParticleEffects();
}

// Add ripple effect to buttons
function addRippleEffect() {
    const buttons = document.querySelectorAll('.btn');
    
    buttons.forEach(button => {
        button.addEventListener('click', function(e) {
            const ripple = document.createElement('span');
            const rect = this.getBoundingClientRect();
            const size = Math.max(rect.width, rect.height);
            const x = e.clientX - rect.left - size / 2;
            const y = e.clientY - rect.top - size / 2;
            
            ripple.style.width = ripple.style.height = size + 'px';
            ripple.style.left = x + 'px';
            ripple.style.top = y + 'px';
            ripple.classList.add('ripple');
            
            this.appendChild(ripple);
            
            setTimeout(() => {
                ripple.remove();
            }, 600);
        });
    });
}

// Setup parallax scrolling
function setupParallaxScrolling() {
    const parallaxElements = document.querySelectorAll('.welcome-hero, .stats-card');
    
    window.addEventListener('scroll', () => {
        const scrolled = window.pageYOffset;
        
        parallaxElements.forEach(element => {
            const rate = scrolled * -0.3;
            element.style.transform = `translateY(${rate}px)`;
        });
    });
}

// Typewriter effect for headings
function setupTypewriterEffect() {
    const typewriterElements = document.querySelectorAll('.display-title');
    
    typewriterElements.forEach(element => {
        const text = element.textContent;
        element.textContent = '';
        element.style.borderRight = '3px solid';
        element.style.animation = 'blink 1s infinite';
        
        let i = 0;
        const typeInterval = setInterval(() => {
            element.textContent += text.charAt(i);
            i++;
            
            if (i > text.length) {
                clearInterval(typeInterval);
                element.style.borderRight = 'none';
                element.style.animation = 'none';
            }
        }, 100);
    });
}

// Modern loading states
function setupModernLoadingStates() {
    const forms = document.querySelectorAll('form');
    
    forms.forEach(form => {
        form.addEventListener('submit', function() {
            const button = this.querySelector('button[type="submit"]');
            if (button) {
                button.innerHTML = '<i class="fas fa-spinner fa-pulse"></i> Processing...';
                button.disabled = true;
            }
        });
    });
}

// Particle effects for background
function setupParticleEffects() {
    const particlesContainer = document.createElement('div');
    particlesContainer.className = 'particles-container';
    particlesContainer.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
        z-index: -1;
        overflow: hidden;
    `;
    
    document.body.appendChild(particlesContainer);
    
    // Create floating particles
    for (let i = 0; i < 20; i++) {
        createParticle(particlesContainer);
    }
}

// Create individual particle
function createParticle(container) {
    const particle = document.createElement('div');
    particle.className = 'particle';
    
    const size = Math.random() * 5 + 2;
    const duration = Math.random() * 20 + 10;
    const opacity = Math.random() * 0.3 + 0.1;
    
    particle.style.cssText = `
        position: absolute;
        width: ${size}px;
        height: ${size}px;
        background: radial-gradient(circle, rgba(99, 102, 241, ${opacity}) 0%, transparent 70%);
        border-radius: 50%;
        top: 100%;
        left: ${Math.random() * 100}%;
        animation: floatUp ${duration}s linear infinite;
        animation-delay: ${Math.random() * -duration}s;
    `;
    
    container.appendChild(particle);
}

// ===============================================
// LOADING STATES AND SKELETON SCREENS UTILITIES
// ===============================================

// Loading state manager
const LoadingManager = {
    // Show global loading overlay
    showGlobalLoading(message = 'Loading...') {
        const overlay = this.getOrCreateOverlay();
        const content = overlay.querySelector('.loading-content');
        if (content) {
            const messageEl = content.querySelector('.loading-message');
            if (messageEl) messageEl.textContent = message;
        }
        overlay.classList.add('active');
        document.body.style.overflow = 'hidden';
    },
    
    // Hide global loading overlay
    hideGlobalLoading() {
        const overlay = document.querySelector('.loading-overlay');
        if (overlay) {
            overlay.classList.remove('active');
            document.body.style.overflow = '';
            // Remove after animation completes
            setTimeout(() => {
                if (!overlay.classList.contains('active')) {
                    document.body.style.overflow = '';
                }
            }, 300);
        }
    },
    
    // Get or create global loading overlay
    getOrCreateOverlay() {
        let overlay = document.querySelector('.loading-overlay');
        if (!overlay) {
            overlay = document.createElement('div');
            overlay.className = 'loading-overlay';
            overlay.innerHTML = `
                <div class="loading-content text-center">
                    <div class="spinner-border-primary mb-3"></div>
                    <h5 class="loading-message text-muted">Loading...</h5>
                    <p class="text-muted small">Please wait while we process your request</p>
                </div>
            `;
            document.body.appendChild(overlay);
        }
        return overlay;
    },
    
    // Show button loading state
    showButtonLoading(button, text = 'Loading...') {
        if (!button) return;
        
        // Store original state
        if (!button.dataset.originalText) {
            button.dataset.originalText = button.innerHTML;
            button.dataset.originalDisabled = button.disabled;
        }
        
        button.innerHTML = `<i class="fas fa-spinner fa-spin me-2"></i>${text}`;
        button.disabled = true;
        button.classList.add('loading');
    },
    
    // Hide button loading state
    hideButtonLoading(button) {
        if (!button) return;
        
        const originalText = button.dataset.originalText;
        const originalDisabled = button.dataset.originalDisabled === 'true';
        
        if (originalText) {
            button.innerHTML = originalText;
            delete button.dataset.originalText;
        }
        
        button.disabled = originalDisabled;
        button.classList.remove('loading');
        delete button.dataset.originalDisabled;
    },
    
    // Show form loading state
    showFormLoading(form) {
        if (!form) return;
        
        const inputs = form.querySelectorAll('input, textarea, select');
        const buttons = form.querySelectorAll('button');
        
        inputs.forEach(input => {
            input.disabled = true;
            input.parentElement.classList.add('loading');
        });
        
        buttons.forEach(button => {
            this.showButtonLoading(button);
        });
        
        form.classList.add('form-loading');
    },
    
    // Hide form loading state
    hideFormLoading(form) {
        if (!form) return;
        
        const inputs = form.querySelectorAll('input, textarea, select');
        const buttons = form.querySelectorAll('button');
        
        inputs.forEach(input => {
            if (!input.hasAttribute('readonly')) {
                input.disabled = false;
            }
            input.parentElement.classList.remove('loading');
        });
        
        buttons.forEach(button => {
            this.hideButtonLoading(button);
        });
        
        form.classList.remove('form-loading');
    },
    
    // Show content loading state
    showContentLoading(container, message = 'Loading content...') {
        if (!container) return;
        
        container.classList.add('content-loading');
        
        // Add loading indicator if it doesn't exist
        if (!container.querySelector('.content-loading-indicator')) {
            const indicator = document.createElement('div');
            indicator.className = 'content-loading-indicator';
            indicator.innerHTML = `
                <div class="text-center py-5">
                    <div class="spinner-border-primary mb-3"></div>
                    <p class="text-muted">${message}</p>
                </div>
            `;
            container.appendChild(indicator);
        }
    },
    
    // Hide content loading state
    hideContentLoading(container) {
        if (!container) return;
        
        container.classList.remove('content-loading');
        
        const indicator = container.querySelector('.content-loading-indicator');
        if (indicator) {
            indicator.remove();
        }
    },
    
    // Show table loading state
    showTableLoading(table) {
        if (!table) return;
        
        table.classList.add('table-loading');
        
        // Create loading overlay for table
        if (!table.querySelector('.table-loading-overlay')) {
            const overlay = document.createElement('div');
            overlay.className = 'table-loading-overlay';
            overlay.innerHTML = `
                <div class="d-flex align-items-center justify-content-center h-100">
                    <div class="text-center">
                        <div class="spinner-border-primary mb-2"></div>
                        <small class="text-muted">Loading data...</small>
                    </div>
                </div>
            `;
            table.style.position = 'relative';
            table.appendChild(overlay);
        }
    },
    
    // Hide table loading state
    hideTableLoading(table) {
        if (!table) return;
        
        table.classList.remove('table-loading');
        
        const overlay = table.querySelector('.table-loading-overlay');
        if (overlay) {
            overlay.remove();
        }
    }
};

// Skeleton screen generator
const SkeletonGenerator = {
    // Generate skeleton for dashboard stats
    generateDashboardSkeleton(container) {
        if (!container) return;
        
        const skeletonHTML = `
            <div class="skeleton-dashboard">
                ${this.generateStatsCardSkeleton().repeat(4)}
            </div>
        `;
        
        container.innerHTML = skeletonHTML;
        container.classList.add('skeleton-container');
    },
    
    // Generate skeleton for stats card
    generateStatsCardSkeleton() {
        return `
            <div class="skeleton-stats-card">
                <div class="skeleton skeleton-text skeleton-text-short mb-2"></div>
                <div class="skeleton skeleton-text skeleton-text-xl mb-3"></div>
                <div class="skeleton skeleton-text skeleton-text-medium"></div>
            </div>
        `;
    },
    
    // Generate skeleton for book grid
    generateBookGridSkeleton(container, count = 8) {
        if (!container) return;
        
        const skeletonHTML = `
            <div class="skeleton-book-grid">
                ${this.generateBookCardSkeleton().repeat(count)}
            </div>
        `;
        
        container.innerHTML = skeletonHTML;
        container.classList.add('skeleton-container');
    },
    
    // Generate skeleton for book card
    generateBookCardSkeleton() {
        return `
            <div class="skeleton-book-card">
                <div class="skeleton skeleton-rectangle skeleton-rectangle-sm mb-3"></div>
                <div class="skeleton skeleton-text skeleton-text-lg mb-2"></div>
                <div class="skeleton skeleton-text skeleton-text-medium mb-2"></div>
                <div class="skeleton skeleton-text skeleton-text-short mb-3"></div>
                <div class="d-flex gap-2">
                    <div class="skeleton skeleton-button skeleton-button-sm"></div>
                    <div class="skeleton skeleton-button skeleton-button-sm"></div>
                </div>
            </div>
        `;
    },
    
    // Generate skeleton for table
    generateTableSkeleton(container, rows = 5, columns = 4) {
        if (!container) return;
        
        let tableHTML = '<div class="skeleton-table">';
        
        for (let i = 0; i < rows; i++) {
            tableHTML += '<div class="skeleton-table-row">';
            for (let j = 0; j < columns; j++) {
                const cellClass = j === 0 ? 'skeleton-table-cell-narrow' : 
                                  j === columns - 1 ? 'skeleton-table-cell-narrow' : 
                                  'skeleton-table-cell';
                tableHTML += `<div class="skeleton skeleton-table-cell ${cellClass}"></div>`;
            }
            tableHTML += '</div>';
        }
        
        tableHTML += '</div>';
        
        container.innerHTML = tableHTML;
        container.classList.add('skeleton-container');
    },
    
    // Generate skeleton for list items
    generateListSkeleton(container, count = 5) {
        if (!container) return;
        
        const skeletonHTML = Array(count).fill(0).map(() => `
            <div class="skeleton-list-item">
                <div class="skeleton skeleton-avatar"></div>
                <div class="flex-grow-1">
                    <div class="skeleton skeleton-text skeleton-text-medium mb-2"></div>
                    <div class="skeleton skeleton-text skeleton-text-short"></div>
                </div>
                <div class="skeleton skeleton-button skeleton-button-sm"></div>
            </div>
        `).join('');
        
        container.innerHTML = skeletonHTML;
        container.classList.add('skeleton-container');
    },
    
    // Remove skeleton and show content
    showContent(container, content) {
        if (!container) return;
        
        // Fade out skeleton
        container.style.opacity = '0';
        
        setTimeout(() => {
            container.innerHTML = content;
            container.classList.remove('skeleton-container');
            container.style.opacity = '1';
        }, 300);
    }
};

// Progressive loading utilities
const ProgressiveLoader = {
    // Initialize progressive loading for page elements
    initPageLoading() {
        // Add loading class to page elements
        const elements = document.querySelectorAll('.card, .stats-card, .book-card');
        elements.forEach((el, index) => {
            el.classList.add('js-loading');
            setTimeout(() => {
                el.classList.add('loaded');
            }, 100 + (index * 50));
        });
    },
    
    // Lazy load images with fade effect
    lazyLoadImages() {
        const images = document.querySelectorAll('img[data-src]');
        
        if ('IntersectionObserver' in window) {
            const imageObserver = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const img = entry.target;
                        this.loadImage(img);
                        imageObserver.unobserve(img);
                    }
                });
            });
            
            images.forEach(img => imageObserver.observe(img));
        } else {
            // Fallback for browsers without IntersectionObserver
            images.forEach(img => this.loadImage(img));
        }
    },
    
    // Load individual image
    loadImage(img) {
        const container = img.parentElement;
        container.classList.add('loading');
        
        const tempImg = new Image();
        tempImg.onload = () => {
            img.src = tempImg.src;
            img.classList.add('lazy-fade-in');
            
            setTimeout(() => {
                img.classList.add('loaded');
                container.classList.remove('loading');
            }, 100);
        };
        
        tempImg.onerror = () => {
            img.src = '/public/images/placeholder.png'; // Fallback image
            container.classList.remove('loading');
        };
        
        tempImg.src = img.dataset.src;
    }
};

// Network status monitoring
const NetworkMonitor = {
    init() {
        this.createStatusIndicator();
        this.bindEvents();
        this.checkConnection();
    },
    
    createStatusIndicator() {
        const indicator = document.createElement('div');
        indicator.className = 'network-status';
        indicator.id = 'networkStatus';
        document.body.appendChild(indicator);
    },
    
    bindEvents() {
        window.addEventListener('online', () => this.showStatus('online', 'Connected'));
        window.addEventListener('offline', () => this.showStatus('offline', 'No internet connection'));
        
        // Monitor slow connections
        if ('connection' in navigator) {
            navigator.connection.addEventListener('change', () => {
                if (navigator.connection.effectiveType === 'slow-2g' || 
                    navigator.connection.effectiveType === '2g') {
                    this.showStatus('slow', 'Slow connection detected');
                }
            });
        }
    },
    
    showStatus(type, message) {
        const indicator = document.getElementById('networkStatus');
        if (!indicator) return;
        
        indicator.className = `network-status ${type}`;
        indicator.textContent = message;
        indicator.classList.add('show');
        
        // Auto-hide online status after 3 seconds
        if (type === 'online') {
            setTimeout(() => {
                indicator.classList.remove('show');
            }, 3000);
        }
    },
    
    checkConnection() {
        if (!navigator.onLine) {
            this.showStatus('offline', 'No internet connection');
        }
    }
};

// Enhanced form submission with loading states
const FormHandler = {
    init() {
        this.bindFormSubmissions();
        this.bindAsyncForms();
    },
    
    bindFormSubmissions() {
        const forms = document.querySelectorAll('form:not([data-no-loading])');
        
        forms.forEach(form => {
            form.addEventListener('submit', (e) => {
                const submitBtn = form.querySelector('button[type="submit"]');
                
                if (form.checkValidity()) {
                    LoadingManager.showFormLoading(form);
                    
                    // For AJAX forms, prevent default and handle manually
                    if (form.hasAttribute('data-ajax')) {
                        e.preventDefault();
                        this.handleAjaxForm(form);
                    }
                }
            });
        });
    },
    
    bindAsyncForms() {
        const asyncForms = document.querySelectorAll('form[data-async]');
        
        asyncForms.forEach(form => {
            form.addEventListener('submit', async (e) => {
                e.preventDefault();
                
                const formData = new FormData(form);
                const url = form.action || window.location.href;
                const method = form.method || 'POST';
                
                try {
                    LoadingManager.showFormLoading(form);
                    
                    const response = await fetch(url, {
                        method: method,
                        body: formData
                    });
                    
                    if (response.ok) {
                        const result = await response.json();
                        this.handleFormSuccess(form, result);
                    } else {
                        throw new Error('Network response was not ok');
                    }
                } catch (error) {
                    this.handleFormError(form, error);
                } finally {
                    LoadingManager.hideFormLoading(form);
                }
            });
        });
    },
    
    handleAjaxForm(form) {
        const formData = new FormData(form);
        const url = form.action || window.location.href;
        
        fetch(url, {
            method: form.method || 'POST',
            body: formData
        })
        .then(response => response.json())
        .then(result => this.handleFormSuccess(form, result))
        .catch(error => this.handleFormError(form, error))
        .finally(() => LoadingManager.hideFormLoading(form));
    },
    
    handleFormSuccess(form, result) {
        if (result.redirect) {
            LoadingManager.showGlobalLoading('Redirecting...');
            window.location.href = result.redirect;
        } else if (result.message) {
            showNotification(result.message, 'success');
        }
    },
    
    handleFormError(form, error) {
        console.error('Form submission error:', error);
        showNotification('An error occurred. Please try again.', 'error');
    }
};

// Initialize loading systems when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    // Initialize loading systems
    NetworkMonitor.init();
    FormHandler.init();
    ProgressiveLoader.initPageLoading();
    ProgressiveLoader.lazyLoadImages();
    
    // Add loading states to navigation links
    const navLinks = document.querySelectorAll('.nav-link:not([href^="#"])');
    navLinks.forEach(link => {
        link.addEventListener('click', function() {
            if (!this.hasAttribute('data-no-loading')) {
                LoadingManager.showGlobalLoading('Loading page...');
            }
        });
    });
    
    // Add loading states to buttons with data attributes
    const loadingButtons = document.querySelectorAll('[data-loading-text]');
    loadingButtons.forEach(button => {
        button.addEventListener('click', function() {
            const loadingText = this.dataset.loadingText;
            LoadingManager.showButtonLoading(this, loadingText);
        });
    });
});

// Export utilities for global use
window.LoadingManager = LoadingManager;
window.SkeletonGenerator = SkeletonGenerator;
window.ProgressiveLoader = ProgressiveLoader;
window.NetworkMonitor = NetworkMonitor;
