function toggleNotifications(){
    notification_dropdown = document.getElementById('notificationDropdown');
    if(!notification_dropdown){
        notification_dropdown = document.createElement('div');
        notification_dropdown.id = "notificationDropdown";
        notification_dropdown.style.position = "absolute";
        notification_dropdown.style.top = "60px";
        notification_dropdown.style.right = "70px";
        notification_dropdown.style.width = "350px";
        notification_dropdown.style.maxHeight = "400px";
        notification_dropdown.style.overflowY = "auto";
        notification_dropdown.style.background = "white";
        notification_dropdown.style.boxShadow = "0 4px 15px rgba(0,0,0,0.15)";
        notification_dropdown.style.borderRadius = "12px";
        notification_dropdown.style.zIndex = "1001";
        notification_dropdown.innerHTML = `
            <div style="padding:15px; border-bottom:1px solid #eee; font-weight:bold; color:#333;">Notifications</div>
            <div id="notificationList" style="max-height:350px; overflow-y:auto;"></div>
        `;
        document.body.appendChild(notification_dropdown);
    }
    if(notification_dropdown.style.display === "block"){
        notification_dropdown.style.display = "none";
    }
    else {
        notification_dropdown.style.display = "block";
        fetch('/api/notifications?limit=10')
            .then(res => res.json())
            .then(data => {
                const notificationList = document.getElementById('notificationList');
                notificationList.innerHTML = '';
                if(data.notifications && data.notifications.length > 0){
                    data.notifications.forEach(notification => {
                        const item = document.createElement('div');
                        const icon = notification.type === 'booking' ? '✓' : notification.type === 'offer' ? '🎁' : '⭐';
                        item.style.cssText = `padding:12px 15px; border-bottom:1px solid #f0f0f0; cursor:pointer; hover:background:#f9f9f9; transition:0.2s;`;
                        item.onmouseover = () => item.style.background = "#f9f9f9";
                        item.onmouseout = () => item.style.background = "transparent";
                        item.innerHTML = `
                            <div style="display:flex; gap:10px;">
                                <span style="font-size:18px;">${icon}</span>
                                <div style="flex:1;">
                                    <div style="font-weight:bold; color:#333; font-size:13px;">${notification.title}</div>
                                    <div style="color:#666; font-size:12px; margin-top:4px;">${notification.message}</div>
                                    <div style="color:#999; font-size:11px; margin-top:4px;">${new Date(notification.created_at).toLocaleDateString()}</div>
                                </div>
                                ${!notification.is_read ? '<div style="width:8px; height:8px; background:#007bff; border-radius:50%; margin-top:4px;"></div>' : ''}
                            </div>
                        `;
                        notificationList.appendChild(item);
                    });
                markNotificationsAsRead();
                } else {
                    notificationList.innerHTML = '<div style="padding:15px; text-align:center; color:#888;">No notifications</div>';
                }
            })
            .catch(err => console.error('Error loading notifications:', err));
    }
}
function toggleUserMenu(){
    user_menu_dropdown = document.getElementById('userMenuDropdown');
    if(!user_menu_dropdown){
        user_menu_dropdown = document.createElement('div');
        user_menu_dropdown.id = "userMenuDropdown";
        user_menu_dropdown.style.position = "absolute";
        user_menu_dropdown.style.top = "60px";
        user_menu_dropdown.style.right = "20px";
        user_menu_dropdown.style.background = "white";
        user_menu_dropdown.style.boxShadow = "0 2px 10px rgba(0,0,0,0.1)";
        user_menu_dropdown.style.borderRadius = "10px";
        user_menu_dropdown.style.overflow = "hidden";
        user_menu_dropdown.style.zIndex = "1001";
        user_menu_dropdown.innerHTML = `
            <a href="/profile" style="display:block; padding:15px 20px; color:#333; text-decoration:none;">My Profile</a>
            <a href="/settings" style="display:block; padding:15px 20px; color:#333; text-decoration:none;">Settings</a>
            <a href="/logout" style="display:block; padding:15px 20px; color:#333; text-decoration:none;">Logout</a>
        `;
        document.body.appendChild(user_menu_dropdown);
    }
    if(user_menu_dropdown.style.display === "block"){
        user_menu_dropdown.style.display = "none";
    } else {
        user_menu_dropdown.style.display = "block";
    }
}

function loadNotifications() {
    fetch('/api/notifications?unread_only=true')
        .then(res => res.json())
        .then(data => {
            if (data.unread_count) {
                document.getElementById('notificationCount').textContent = data.unread_count;
            }
        })
        .catch(err => console.error('Error loading notifications:', err));
}
function markNotificationsAsRead() {
    fetch('/api/notifications/mark_read', { method: 'POST' })

        .then(res => res.json())
        .then(data => {
            if (data.success) {
                document.getElementById('notificationCount').textContent = '';
            }
        });
}
function closeDropdowns(event) {
    const notificationDropdown = document.getElementById('notificationDropdown');
    const userMenuDropdown = document.getElementById('userMenuDropdown');
    if (userMenuDropdown.style.display == 'none' && notificationDropdown.style.display == 'none') {
        return;
    }
    if (notificationDropdown && !notificationDropdown.contains(event.target) && event.target.id !== 'notificationIcon') {
        notificationDropdown.style.display = 'none';
    }
    if (userMenuDropdown && !userMenuDropdown.contains(event.target) && event.target.id !== 'userAvatar') {
        userMenuDropdown.style.display = 'none';
    }
}
function searchHostels() {
    const query = document.getElementById('searchInput').value;
    if (query.trim() !== '') {
        window.location.href = `/search?query=${encodeURIComponent(query)}`;
    }
}
document.addEventListener('DOMContentLoaded', function() {
    loadNotifications();
});
const menuToggle = document.getElementById('menuToggle');
const navLinks = document.getElementById('navLinks');

menuToggle?.addEventListener('click', () => {
    navLinks.classList.toggle('open');
});