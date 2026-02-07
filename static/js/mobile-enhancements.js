/* ============================================================================
   MOBILE-FRIENDLY JAVASCRIPT ENHANCEMENTS FOR HOSTELO HUB
   Add this after user_script.js
   ============================================================================ */

// ============================================================================
// 1. MOBILE DETECTION & VIEWPORT MANAGEMENT
// ============================================================================

const isMobile = {
    Android: () => navigator.userAgent.match(/Android/i),
    BlackBerry: () => navigator.userAgent.match(/BlackBerry/i),
    iOS: () => navigator.userAgent.match(/iPhone|iPad|iPod/i),
    Opera: () => navigator.userAgent.match(/Opera Mini/i),
    Windows: () => navigator.userAgent.match(/IEMobile/i) || navigator.userAgent.match(/WPDesktop/i),
    any: function() {
        return (this.Android() || this.BlackBerry() || this.iOS() || this.Opera() || this.Windows());
    }
};

// Add mobile class to body
if (isMobile.any()) {
    document.body.classList.add('is-mobile');
}

// Detect if device is in standalone mode (PWA)
if (window.matchMedia('(display-mode: standalone)').matches) {
    document.body.classList.add('is-standalone');
}

// Viewport height fix for mobile browsers (fixes 100vh issues)
function setViewportHeight() {
    const vh = window.innerHeight * 0.01;
    document.documentElement.style.setProperty('--vh', `${vh}px`);
}

setViewportHeight();
window.addEventListener('resize', setViewportHeight);
window.addEventListener('orientationchange', setViewportHeight);

// ============================================================================
// 2. ENHANCED MOBILE NAVIGATION
// ============================================================================

function initMobileNav() {
    const menuToggle = document.getElementById('menuToggle');
    const navLinks = document.getElementById('navLinks');
    const body = document.body;
    
    if (!menuToggle || !navLinks) return;
    
    // Toggle menu
    menuToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        const isOpen = navLinks.classList.toggle('open');
        menuToggle.classList.toggle('active');
        
        // Prevent body scroll when menu is open
        if (isOpen) {
            body.style.overflow = 'hidden';
        } else {
            body.style.overflow = '';
        }
    });
    
    // Close menu when clicking outside
    document.addEventListener('click', (e) => {
        if (navLinks.classList.contains('open') && 
            !navLinks.contains(e.target) && 
            !menuToggle.contains(e.target)) {
            navLinks.classList.remove('open');
            menuToggle.classList.remove('active');
            body.style.overflow = '';
        }
    });
    
    // Close menu when clicking on a link
    const navLinksItems = navLinks.querySelectorAll('a');
    navLinksItems.forEach(link => {
        link.addEventListener('click', () => {
            navLinks.classList.remove('open');
            menuToggle.classList.remove('active');
            body.style.overflow = '';
        });
    });
    
    // Handle menu on window resize
    window.addEventListener('resize', () => {
        if (window.innerWidth > 768 && navLinks.classList.contains('open')) {
            navLinks.classList.remove('open');
            menuToggle.classList.remove('active');
            body.style.overflow = '';
        }
    });
}

// ============================================================================
// 3. TOUCH-FRIENDLY DROPDOWNS
// ============================================================================

function initMobileDropdowns() {
    // Enhanced notification toggle for mobile
    window.toggleNotifications = function() {
        const dropdown = document.getElementById('notificationDropdown');
        const userMenu = document.getElementById('userMenuDropdown');
        
        // Close user menu if open
        if (userMenu && userMenu.style.display === 'block') {
            userMenu.style.display = 'none';
        }
        
        if (!dropdown) {
            const newDropdown = createNotificationDropdown();
            document.body.appendChild(newDropdown);
        }
        
        const notificationDropdown = document.getElementById('notificationDropdown');
        
        if (notificationDropdown.style.display === 'block') {
            notificationDropdown.style.display = 'none';
            document.body.style.overflow = '';
        } else {
            notificationDropdown.style.display = 'block';
            if (isMobile.any()) {
                document.body.style.overflow = 'hidden'; // Prevent background scroll
            }
            loadNotifications();
        }
    };
    
    // Enhanced user menu toggle for mobile
    window.toggleUserMenu = function() {
        const dropdown = document.getElementById('userMenuDropdown');
        const notificationMenu = document.getElementById('notificationDropdown');
        
        // Close notification menu if open
        if (notificationMenu && notificationMenu.style.display === 'block') {
            notificationMenu.style.display = 'none';
        }
        
        if (!dropdown) {
            const newDropdown = createUserMenuDropdown();
            document.body.appendChild(newDropdown);
        }
        
        const userMenuDropdown = document.getElementById('userMenuDropdown');
        
        if (userMenuDropdown.style.display === 'block') {
            userMenuDropdown.style.display = 'none';
            document.body.style.overflow = '';
        } else {
            userMenuDropdown.style.display = 'block';
            if (isMobile.any()) {
                document.body.style.overflow = 'hidden'; // Prevent background scroll
            }
        }
    };
}

function createNotificationDropdown() {
    const dropdown = document.createElement('div');
    dropdown.id = 'notificationDropdown';
    dropdown.style.cssText = `
        position: fixed;
        display: none;
        z-index: 1001;
    `;
    
    if (isMobile.any()) {
        dropdown.style.cssText += `
            top: 62px;
            left: 15px;
            right: 15px;
            max-height: 70vh;
            border-radius: 10px;
        `;
    } else {
        dropdown.style.cssText += `
            top: 60px;
            right: 70px;
            width: 350px;
            max-height: 400px;
            border-radius: 12px;
        `;
    }
    
    dropdown.style.cssText += `
        overflow-y: auto;
        background: white;
        box-shadow: 0 4px 15px rgba(0,0,0,0.15);
    `;
    
    dropdown.innerHTML = `
        <div style="padding:15px; border-bottom:1px solid #eee; font-weight:bold; color:#333; position: sticky; top: 0; background: white; z-index: 1;">
            Notifications
            ${isMobile.any() ? '<button onclick="toggleNotifications()" style="float: right; background: none; border: none; font-size: 20px; cursor: pointer;">×</button>' : ''}
        </div>
        <div id="notificationList" style="overflow-y:auto;"></div>
    `;
    
    return dropdown;
}

function createUserMenuDropdown() {
    const dropdown = document.createElement('div');
    dropdown.id = 'userMenuDropdown';
    dropdown.style.cssText = `
        position: fixed;
        display: none;
        background: white;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        overflow: hidden;
        z-index: 1001;
    `;
    
    if (isMobile.any()) {
        dropdown.style.cssText += `
            top: 62px;
            left: 15px;
            right: 15px;
            border-radius: 10px;
        `;
    } else {
        dropdown.style.cssText += `
            top: 60px;
            right: 20px;
            border-radius: 10px;
        `;
    }
    
    dropdown.innerHTML = `
        <a href="/profile" style="display:block; padding:${isMobile.any() ? '18px' : '15px'} 20px; color:#333; text-decoration:none; border-bottom: 1px solid #eee;">
            <i class="fas fa-user" style="margin-right: 10px;"></i>My Profile
        </a>
        <a href="/settings" style="display:block; padding:${isMobile.any() ? '18px' : '15px'} 20px; color:#333; text-decoration:none; border-bottom: 1px solid #eee;">
            <i class="fas fa-cog" style="margin-right: 10px;"></i>Settings
        </a>
        <a href="/logout" style="display:block; padding:${isMobile.any() ? '18px' : '15px'} 20px; color:#333; text-decoration:none;">
            <i class="fas fa-sign-out-alt" style="margin-right: 10px;"></i>Logout
        </a>
    `;
    
    return dropdown;
}

// Enhanced close dropdowns for mobile
function closeDropdowns(event) {
    const notificationDropdown = document.getElementById('notificationDropdown');
    const userMenuDropdown = document.getElementById('userMenuDropdown');
    
    if (notificationDropdown && notificationDropdown.style.display === 'block') {
        if (!notificationDropdown.contains(event.target) && 
            event.target.id !== 'notificationIcon' &&
            !event.target.closest('.notification-icon')) {
            notificationDropdown.style.display = 'none';
            document.body.style.overflow = '';
        }
    }
    
    if (userMenuDropdown && userMenuDropdown.style.display === 'block') {
        if (!userMenuDropdown.contains(event.target) && 
            event.target.id !== 'userAvatar' &&
            !event.target.closest('.user-menu')) {
            userMenuDropdown.style.display = 'none';
            document.body.style.overflow = '';
        }
    }
}

// ============================================================================
// 4. TOUCH GESTURE SUPPORT
// ============================================================================

function initTouchGestures() {
    let touchStartX = 0;
    let touchEndX = 0;
    let touchStartY = 0;
    let touchEndY = 0;
    
    const navLinks = document.getElementById('navLinks');
    
    if (!navLinks) return;
    
    // Swipe to close navigation
    navLinks.addEventListener('touchstart', (e) => {
        touchStartX = e.changedTouches[0].screenX;
        touchStartY = e.changedTouches[0].screenY;
    }, { passive: true });
    
    navLinks.addEventListener('touchend', (e) => {
        touchEndX = e.changedTouches[0].screenX;
        touchEndY = e.changedTouches[0].screenY;
        handleSwipe();
    }, { passive: true });
    
    function handleSwipe() {
        const swipeThreshold = 50;
        const swipeDistance = touchEndX - touchStartX;
        const verticalSwipe = Math.abs(touchEndY - touchStartY);
        
        // Only handle horizontal swipes
        if (verticalSwipe < swipeThreshold) {
            // Swipe left to close menu
            if (swipeDistance < -swipeThreshold && navLinks.classList.contains('open')) {
                navLinks.classList.remove('open');
                document.getElementById('menuToggle')?.classList.remove('active');
                document.body.style.overflow = '';
            }
        }
    }
}

// ============================================================================
// 5. PULL TO REFRESH (Optional)
// ============================================================================

function initPullToRefresh() {
    if (!isMobile.any()) return;
    
    let touchStartY = 0;
    let touchCurrentY = 0;
    let refreshThreshold = 80;
    let isRefreshing = false;
    
    const refreshIndicator = document.createElement('div');
    refreshIndicator.id = 'pull-refresh-indicator';
    refreshIndicator.style.cssText = `
        position: fixed;
        top: 0;
        left: 50%;
        transform: translateX(-50%) translateY(-100px);
        background: white;
        padding: 10px 20px;
        border-radius: 20px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        z-index: 9999;
        transition: transform 0.3s ease;
        font-size: 14px;
        color: #666;
    `;
    refreshIndicator.innerHTML = '<i class="fas fa-sync-alt"></i> Pull to refresh';
    document.body.appendChild(refreshIndicator);
    
    document.addEventListener('touchstart', (e) => {
        if (window.scrollY === 0) {
            touchStartY = e.touches[0].clientY;
        }
    }, { passive: true });
    
    document.addEventListener('touchmove', (e) => {
        if (isRefreshing) return;
        
        touchCurrentY = e.touches[0].clientY;
        const pullDistance = touchCurrentY - touchStartY;
        
        if (pullDistance > 0 && window.scrollY === 0) {
            const translateY = Math.min(pullDistance / 2, refreshThreshold);
            refreshIndicator.style.transform = `translateX(-50%) translateY(${translateY - 100}px)`;
            
            if (pullDistance > refreshThreshold) {
                refreshIndicator.innerHTML = '<i class="fas fa-sync-alt fa-spin"></i> Release to refresh';
            } else {
                refreshIndicator.innerHTML = '<i class="fas fa-sync-alt"></i> Pull to refresh';
            }
        }
    }, { passive: true });
    
    document.addEventListener('touchend', () => {
        const pullDistance = touchCurrentY - touchStartY;
        
        if (pullDistance > refreshThreshold && !isRefreshing) {
            isRefreshing = true;
            refreshIndicator.innerHTML = '<i class="fas fa-sync-alt fa-spin"></i> Refreshing...';
            refreshIndicator.style.transform = 'translateX(-50%) translateY(10px)';
            
            // Simulate refresh - replace with actual refresh logic
            setTimeout(() => {
                window.location.reload();
            }, 1000);
        } else {
            refreshIndicator.style.transform = 'translateX(-50%) translateY(-100px)';
        }
        
        touchStartY = 0;
        touchCurrentY = 0;
    }, { passive: true });
}

// ============================================================================
// 6. SMOOTH SCROLLING WITH MOBILE OPTIMIZATION
// ============================================================================

function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const href = this.getAttribute('href');
            if (href === '#') return;
            
            e.preventDefault();
            const target = document.querySelector(href);
            
            if (target) {
                const navbarHeight = document.querySelector('.navbar')?.offsetHeight || 0;
                const targetPosition = target.offsetTop - navbarHeight - 20;
                
                window.scrollTo({
                    top: targetPosition,
                    behavior: 'smooth'
                });
                
                // Close mobile menu if open
                const navLinks = document.getElementById('navLinks');
                const menuToggle = document.getElementById('menuToggle');
                if (navLinks?.classList.contains('open')) {
                    navLinks.classList.remove('open');
                    menuToggle?.classList.remove('active');
                    document.body.style.overflow = '';
                }
            }
        });
    });
}

// ============================================================================
// 7. LAZY LOADING FOR IMAGES
// ============================================================================

function initLazyLoading() {
    const lazyImages = document.querySelectorAll('img[data-src]');
    
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.removeAttribute('data-src');
                    imageObserver.unobserve(img);
                }
            });
        }, {
            rootMargin: '50px' // Start loading 50px before image enters viewport
        });
        
        lazyImages.forEach(img => imageObserver.observe(img));
    } else {
        // Fallback for older browsers
        lazyImages.forEach(img => {
            img.src = img.dataset.src;
            img.removeAttribute('data-src');
        });
    }
}

// ============================================================================
// 8. TOUCH-FRIENDLY CARD INTERACTIONS
// ============================================================================

function initCardInteractions() {
    const cards = document.querySelectorAll('.hostel-card, .feature-card, .city-localities-card');
    
    cards.forEach(card => {
        let touchStartTime = 0;
        let touchEndTime = 0;
        
        card.addEventListener('touchstart', () => {
            touchStartTime = new Date().getTime();
            card.style.transform = 'scale(0.98)';
        }, { passive: true });
        
        card.addEventListener('touchend', () => {
            touchEndTime = new Date().getTime();
            card.style.transform = '';
            
            // Quick tap (< 200ms) - treat as click
            if (touchEndTime - touchStartTime < 200) {
                // Handle card click if needed
            }
        }, { passive: true });
        
        card.addEventListener('touchcancel', () => {
            card.style.transform = '';
        }, { passive: true });
    });
}

// ============================================================================
// 9. OPTIMIZED SEARCH FUNCTIONALITY
// ============================================================================

function initMobileSearch() {
    const searchInput = document.getElementById('searchInput');
    const searchBtn = document.getElementById('searchBtn') || document.querySelector('.search-btn');
    
    if (!searchInput) return;
    
    // Prevent zoom on input focus for iOS
    if (isMobile.iOS()) {
        searchInput.style.fontSize = '16px';
    }
    
    // Enhanced search function
    window.searchHostels = function() {
        const query = searchInput.value.trim();
        if (query !== '') {
            // Show loading state
            if (searchBtn) {
                const originalText = searchBtn.innerHTML;
                searchBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Searching...';
                searchBtn.disabled = true;
                
                // Simulate search delay
                setTimeout(() => {
                    window.location.href = `/search?query=${encodeURIComponent(query)}`;
                }, 300);
            } else {
                window.location.href = `/search?query=${encodeURIComponent(query)}`;
            }
        }
    };
    
    // Search on enter key
    searchInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            searchHostels();
        }
    });
    
    // Search button click
    if (searchBtn) {
        searchBtn.addEventListener('click', (e) => {
            e.preventDefault();
            searchHostels();
        });
    }
}

// ============================================================================
// 10. OFFLINE DETECTION
// ============================================================================

function initOfflineDetection() {
    function updateOnlineStatus() {
        const isOnline = navigator.onLine;
        const offlineIndicator = document.getElementById('offline-indicator') || createOfflineIndicator();
        
        if (!isOnline) {
            offlineIndicator.style.display = 'block';
        } else {
            offlineIndicator.style.display = 'none';
        }
    }
    
    function createOfflineIndicator() {
        const indicator = document.createElement('div');
        indicator.id = 'offline-indicator';
        indicator.style.cssText = `
            position: fixed;
            top: ${isMobile.any() ? '62px' : '70px'};
            left: 50%;
            transform: translateX(-50%);
            background: #F44336;
            color: white;
            padding: 10px 20px;
            border-radius: 20px;
            font-size: 14px;
            z-index: 9999;
            display: none;
            box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        `;
        indicator.innerHTML = '<i class="fas fa-wifi" style="margin-right: 8px;"></i>No internet connection';
        document.body.appendChild(indicator);
        return indicator;
    }
    
    window.addEventListener('online', updateOnlineStatus);
    window.addEventListener('offline', updateOnlineStatus);
    
    // Check initial status
    updateOnlineStatus();
}

// ============================================================================
// 11. PERFORMANCE OPTIMIZATION
// ============================================================================

// Debounce function for resize events
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// Throttle function for scroll events
function throttle(func, limit) {
    let inThrottle;
    return function(...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Optimized scroll handler
const handleScroll = throttle(() => {
    const navbar = document.querySelector('.navbar');
    if (navbar) {
        if (window.scrollY > 50) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
    }
}, 100);

window.addEventListener('scroll', handleScroll, { passive: true });

// ============================================================================
// 12. INITIALIZATION
// ============================================================================

document.addEventListener('DOMContentLoaded', () => {
    console.log('Mobile enhancements loading...');
    
    // Initialize all mobile features
    initMobileNav();
    initMobileDropdowns();
    initTouchGestures();
    initSmoothScroll();
    initLazyLoading();
    initCardInteractions();
    initMobileSearch();
    initOfflineDetection();
    
    // Optional: Enable pull to refresh
    // initPullToRefresh();
    
    // Close dropdowns when clicking outside
    document.addEventListener('click', closeDropdowns);
    document.addEventListener('touchend', closeDropdowns, { passive: true });
    
    // Load existing functions
    if (typeof loadNotifications === 'function') {
        loadNotifications();
    }
    
    console.log('Mobile enhancements loaded successfully!');
    console.log('Device type:', isMobile.any() ? 'Mobile' : 'Desktop');
});

// ============================================================================
// 13. EXPORT FUNCTIONS FOR GLOBAL USE
// ============================================================================

window.mobileUtils = {
    isMobile,
    debounce,
    throttle,
    setViewportHeight
};
