/* ============================================================================
   SERVICE WORKER REGISTRATION
   Add this script to your main JavaScript file or at the end of HTML body
   ============================================================================ */

// Check if service workers are supported
if ('serviceWorker' in navigator) {
    // Register service worker when page loads
    window.addEventListener('load', () => {
        registerServiceWorker();
    });
}

async function registerServiceWorker() {
    try {
        const registration = await navigator.serviceWorker.register('/service-worker.js', {
            scope: '/'
        });

        console.log('✅ Service Worker registered successfully:', registration.scope);

        // Check for updates
        registration.addEventListener('updatefound', () => {
            const newWorker = registration.installing;
            console.log('🔄 Service Worker update found');

            newWorker.addEventListener('statechange', () => {
                if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                    // New service worker available
                    showUpdateNotification();
                }
            });
        });

        // Check for updates periodically
        setInterval(() => {
            registration.update();
        }, 60 * 60 * 1000); // Check every hour

    } catch (error) {
        console.error('❌ Service Worker registration failed:', error);
    }
}

// Show update notification to user
function showUpdateNotification() {
    const notification = document.createElement('div');
    notification.id = 'sw-update-notification';
    notification.style.cssText = `
        position: fixed;
        bottom: 20px;
        left: 50%;
        transform: translateX(-50%);
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 15px 20px;
        border-radius: 10px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
        z-index: 10000;
        display: flex;
        align-items: center;
        gap: 15px;
        max-width: 90%;
        animation: slideUp 0.3s ease;
    `;

    notification.innerHTML = `
        <div style="flex: 1;">
            <strong style="display: block; margin-bottom: 5px;">New version available!</strong>
            <span style="font-size: 13px; opacity: 0.9;">Click refresh to update the app</span>
        </div>
        <button onclick="refreshApp()" style="
            background: white;
            color: #667eea;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            font-weight: 600;
            cursor: pointer;
            font-size: 14px;
        ">Refresh</button>
        <button onclick="this.parentElement.remove()" style="
            background: transparent;
            border: none;
            color: white;
            font-size: 20px;
            cursor: pointer;
            padding: 5px;
        ">×</button>
    `;

    // Add animation
    const style = document.createElement('style');
    style.textContent = `
        @keyframes slideUp {
            from {
                transform: translateX(-50%) translateY(100px);
                opacity: 0;
            }
            to {
                transform: translateX(-50%) translateY(0);
                opacity: 1;
            }
        }
    `;
    document.head.appendChild(style);
    document.body.appendChild(notification);
}

// Refresh the app
window.refreshApp = function() {
    // Tell service worker to skip waiting
    navigator.serviceWorker.ready.then((registration) => {
        registration.waiting?.postMessage({ action: 'skipWaiting' });
    });
    
    // Reload the page
    window.location.reload();
};

// ============================================================================
// PUSH NOTIFICATIONS SETUP (Optional)
// ============================================================================

async function requestNotificationPermission() {
    if (!('Notification' in window)) {
        console.log('This browser does not support notifications');
        return false;
    }

    if (Notification.permission === 'granted') {
        return true;
    }

    if (Notification.permission !== 'denied') {
        const permission = await Notification.requestPermission();
        return permission === 'granted';
    }

    return false;
}

async function subscribeToPushNotifications() {
    try {
        const registration = await navigator.serviceWorker.ready;
        
        // Check if already subscribed
        let subscription = await registration.pushManager.getSubscription();
        
        if (subscription) {
            return subscription;
        }

        // Public VAPID key - replace with your own from backend
        const vapidPublicKey = 'YOUR_VAPID_PUBLIC_KEY_HERE';
        
        const convertedVapidKey = urlBase64ToUint8Array(vapidPublicKey);
        
        subscription = await registration.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey: convertedVapidKey
        });

        console.log('✅ Push subscription successful');
        
        // Send subscription to your server
        await fetch('/api/push-subscribe', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(subscription)
        });

        return subscription;
    } catch (error) {
        console.error('❌ Push subscription failed:', error);
        return null;
    }
}

// Helper function to convert VAPID key
function urlBase64ToUint8Array(base64String) {
    const padding = '='.repeat((4 - base64String.length % 4) % 4);
    const base64 = (base64String + padding)
        .replace(/\-/g, '+')
        .replace(/_/g, '/');

    const rawData = window.atob(base64);
    const outputArray = new Uint8Array(rawData.length);

    for (let i = 0; i < rawData.length; ++i) {
        outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
}

// ============================================================================
// INSTALL APP PROMPT (PWA)
// ============================================================================

let deferredPrompt;

window.addEventListener('beforeinstallprompt', (e) => {
    // Prevent Chrome 67 and earlier from automatically showing the prompt
    e.preventDefault();
    
    // Stash the event so it can be triggered later
    deferredPrompt = e;
    
    // Show your custom install button
    showInstallPromotion();
});

function showInstallPromotion() {
    // Create install button if it doesn't exist
    let installButton = document.getElementById('install-app-button');
    
    if (!installButton) {
        installButton = document.createElement('button');
        installButton.id = 'install-app-button';
        installButton.innerHTML = '<i class="fas fa-download"></i> Install App';
        installButton.style.cssText = `
            position: fixed;
            bottom: 80px;
            right: 20px;
            background: linear-gradient(135deg, #F7931E, #FF8C42);
            color: white;
            border: none;
            padding: 12px 20px;
            border-radius: 25px;
            font-weight: 600;
            cursor: pointer;
            box-shadow: 0 4px 15px rgba(247, 147, 30, 0.3);
            z-index: 9999;
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 14px;
            animation: bounce 2s infinite;
        `;
        
        installButton.addEventListener('click', installApp);
        
        // Add bounce animation
        const style = document.createElement('style');
        style.textContent = `
            @keyframes bounce {
                0%, 20%, 50%, 80%, 100% { transform: translateY(0); }
                40% { transform: translateY(-10px); }
                60% { transform: translateY(-5px); }
            }
        `;
        document.head.appendChild(style);
        
        document.body.appendChild(installButton);
    }
}

async function installApp() {
    if (!deferredPrompt) {
        return;
    }
    
    // Show the install prompt
    deferredPrompt.prompt();
    
    // Wait for the user to respond to the prompt
    const { outcome } = await deferredPrompt.userChoice;
    
    console.log(`User response to install prompt: ${outcome}`);
    
    // Clear the deferredPrompt
    deferredPrompt = null;
    
    // Hide the install button
    const installButton = document.getElementById('install-app-button');
    if (installButton) {
        installButton.remove();
    }
}

// Detect if app is installed
window.addEventListener('appinstalled', () => {
    console.log('✅ PWA was installed');
    
    // Hide install button if visible
    const installButton = document.getElementById('install-app-button');
    if (installButton) {
        installButton.remove();
    }
    
    // You can track this event
    // analytics.track('pwa_installed');
});

// ============================================================================
// ONLINE/OFFLINE STATUS
// ============================================================================

function updateOnlineStatus() {
    const isOnline = navigator.onLine;
    
    // Dispatch custom event
    window.dispatchEvent(new CustomEvent('connection-changed', {
        detail: { isOnline }
    }));
    
    console.log(isOnline ? '🟢 Online' : '🔴 Offline');
}

window.addEventListener('online', updateOnlineStatus);
window.addEventListener('offline', updateOnlineStatus);

// ============================================================================
// EXAMPLE: REQUEST NOTIFICATION PERMISSION ON USER ACTION
// ============================================================================

// You can call this function when user clicks "Enable Notifications" button
window.enableNotifications = async function() {
    const permitted = await requestNotificationPermission();
    
    if (permitted) {
        await subscribeToPushNotifications();
        alert('✅ Notifications enabled successfully!');
    } else {
        alert('❌ Notification permission denied');
    }
};

// ============================================================================
// CACHE MANAGEMENT
// ============================================================================

// Clear all caches (useful for debugging or user settings)
window.clearAllCaches = async function() {
    if ('serviceWorker' in navigator) {
        const registration = await navigator.serviceWorker.ready;
        registration.active?.postMessage({ action: 'clearCache' });
        
        // Also clear browser caches
        if ('caches' in window) {
            const cacheNames = await caches.keys();
            await Promise.all(cacheNames.map(name => caches.delete(name)));
        }
        
        console.log('✅ All caches cleared');
        return true;
    }
    return false;
};

console.log('📱 PWA features initialized');
