"""
User Routes for Hostelo Hub
Student-facing endpoints
"""

from flask import Blueprint, request, jsonify, session, redirect, url_for, render_template
from functools import wraps
from datetime import datetime
import services.user_service as user_service



user_bp = Blueprint('user', __name__, url_prefix='/')


# ============================================================================
# AUTHENTICATION MIDDLEWARE
# ============================================================================

def login_required(f):
    """Decorator to require user login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'student_id' not in session:
            return jsonify({'success': False, 'error': 'Login required'}), 401
        return f(*args, **kwargs)
    return decorated_function


def get_current_student_id():
    """Get current logged-in student ID from session"""
    return session.get('student_id')

def is_new_user():
    """Check if the current user is new (profile incomplete)"""
    student_id = get_current_student_id()
    if not student_id:
        return False
    return user_service.is_student_profile_incomplete(student_id)

# ============================================================================
# LANDING & HOME ROUTES
# ============================================================================

@user_bp.route('/')
def home():
    """Landing page"""
    if 'student_id' in session:
        return redirect(url_for('user.profile'))
    return render_template('user/home.html')


@user_bp.route('/api/landing')
def api_landing_data():
    """Get landing page data"""
    data = user_service.get_landing_page_data()
    return jsonify(data)


@user_bp.route('/api/cities')
def api_get_cities():
    """Get all cities with localities"""
    data = user_service.get_cities_with_localities()
    return jsonify({'success': True, 'cities': data})


# ============================================================================
# AUTHENTICATION ROUTES
# ============================================================================

@user_bp.route('/login', methods=['GET'])
def login_page():
    """Login/Register page"""
    if 'student_id' in session:
        return redirect(url_for('user.profile'))
    return render_template('user/login.html')


@user_bp.route('/api/auth/send-otp', methods=['POST'])
def api_send_otp():
    """Send OTP to phone number"""
    data = request.json
    phone = data.get('phone')
    
    if not phone or len(phone) != 10:
        return jsonify({'success': False, 'error': 'Invalid phone number'}), 400
    
    result = user_service.send_otp_to_phone(phone, purpose='login')
    return jsonify(result)


@user_bp.route('/api/auth/verify-otp', methods=['POST'])
def api_verify_otp():
    """Verify OTP and login"""
    data = request.json
    phone = data.get('phone')
    otp = data.get('otp')
    
    if not phone or not otp:
        return jsonify({'success': False, 'error': 'Phone and OTP required'}), 400
    
    result = user_service.verify_otp_and_login(phone, otp)
    
    if result['success']:
        # Set session
        session['student_id'] = result['student']['id']
        session['student_name'] = result['student'].get('name', 'User')
        session['student_phone'] = phone
        
        # If new user, redirect to profile completion
        if result['is_new_user']:
            result['redirect'] = url_for('user.complete_profile')
        else:
            result['redirect'] = url_for('user.home')
    
    return jsonify(result)


@user_bp.route('/complete-profile', methods=['GET', 'POST'])
@login_required
def complete_profile():
    """Complete profile page for new users"""
    if request.method == 'POST':
        return api_complete_profile()
    
    if is_new_user():    
        return render_template('user/complete-profile.html')
    return redirect(url_for('user.profile'))


@user_bp.route('/api/profile/complete', methods=['POST'])
@login_required
def api_complete_profile():
    """Complete user profile"""
    student_id = get_current_student_id()
    if not is_new_user():
        return {"success":False,"error":"user profile already complete"}
    data = request.json
    
    result = user_service.complete_student_profile(
        student_id=student_id,
        name=data.get('name'),
        email=data.get('email'),
        city=data.get('city'),
        locality=data.get('locality'),
        pincode=data.get('pincode'),
        coaching_institute=data.get('coaching_institute'),
        referred_by_code=data.get('referral_code')
    )
    
    if result['success']:
        session['student_name'] = data.get('name')
    
    return jsonify(result)


@user_bp.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    return redirect(url_for('user.home'))


# ============================================================================
# PROFILE ROUTES
# ============================================================================
@user_bp.route('/dashboard')
@user_bp.route('/profile')
@login_required
def profile():
    """User profile page"""
    if is_new_user():
        return redirect(url_for('user.complete_profile'))
    return render_template('user/profile.html')


@user_bp.route('/api/profile')
@login_required
def api_get_profile():
    """Get user profile"""
    student_id = get_current_student_id()
    data = user_service.get_student_profile(student_id)
    return jsonify(data)


@user_bp.route('/api/profile/update', methods=['PUT'])
@login_required
def api_update_profile():
    """Update user profile"""
    student_id = get_current_student_id()
    data = request.json
    
    result = user_service.update_student_profile(student_id, **data)
    
    if result['success'] and data.get('name'):
        session['student_name'] = data['name']
    
    return jsonify(result)


# ============================================================================
# HOSTEL SEARCH & LISTING ROUTES
# ============================================================================

@user_bp.route('/hostels')
def hostels_listing():
    """Hostels listing page"""
    if is_new_user():
        return redirect(url_for('user.complete_profile'))
    return render_template('user/hostels.html')


@user_bp.route('/api/hostels/search')
def api_search_hostels():
    """Search hostels with filters"""
    # Get query parameters
    query = request.args.get('q')
    city = request.args.get('city')
    locality = request.args.get('locality')
    hostel_type = request.args.get('type', 'all')
    min_rent = request.args.get('min_rent', type=float)
    max_rent = request.args.get('max_rent', type=float)
    facilities = request.args.getlist('facilities[]', type=int)
    sort_by = request.args.get('sort_by', 'rating')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    featured = request.args.get('featured', 'false') == 'true'

    
    student_id = get_current_student_id()
    
    result = user_service.search_hostels(
        query=query,
        city=city,
        locality=locality,
        hostel_type=hostel_type,
        min_rent=min_rent,
        max_rent=max_rent,
        facilities=facilities,
        sort_by=sort_by,
        page=page,
        per_page=per_page,
        student_id=student_id,
        featured=featured
    )
    
    return jsonify(result)


@user_bp.route('/hostels/<int:hostel_id>')
def hostel_detail(hostel_id):
    """Hostel detail page"""
    return render_template('user/hostel-detail.html', hostel_id=hostel_id)


@user_bp.route('/api/hostels/<int:hostel_id>')
def api_hostel_detail(hostel_id):
    """Get detailed hostel information"""
    student_id = get_current_student_id()
    result = user_service.get_hostel_details(hostel_id, student_id)
    return jsonify(result)


@user_bp.route('/api/hostels/<int:hostel_id>/similar')
def api_similar_hostels(hostel_id):
    """Get similar hostels"""
    hostels = user_service.get_similar_hostels(hostel_id)
    return jsonify({'success': True, 'hostels': hostels})


@user_bp.route('/api/hostels/<int:hostel_id>/reviews')
def api_hostel_reviews(hostel_id):
    """Get hostel reviews"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    result = user_service.get_hostel_reviews(hostel_id, page, per_page)
    return jsonify(result)

@user_bp.route('/api/hostels-locations')
def api_hostels_locations():
    """Get locations of all hostels"""
    hostels = user_service.get_all_hostels_locations()
    return jsonify({'success': True, 'hostels': hostels})

@user_bp.route('/api/check-login')
def check_login():
    """Checks if student is logged in or not"""
    if 'student_id' in session:
        return jsonify({'logged_in': True,'new_user':is_new_user()})
    return jsonify({'logged_in': False})

# ============================================================================
# WISHLIST ROUTES
# ============================================================================

@user_bp.route('/wishlist')
@login_required
def wishlist():
    """Wishlist page"""
    if is_new_user():
        return redirect(url_for('user.complete_profile'))
    return render_template('user/wishlist.html')


@user_bp.route('/api/wishlist')
@login_required
def api_get_wishlist():
    """Get user's wishlist"""
    student_id = get_current_student_id()
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    result = user_service.get_wishlist(student_id, page, per_page)
    return jsonify(result)


@user_bp.route('/api/wishlist/add', methods=['POST'])
@login_required
def api_add_to_wishlist():
    """Add hostel to wishlist"""
    student_id = get_current_student_id()
    data = request.json
    hostel_id = data.get('hostel_id')
    
    if not hostel_id:
        return jsonify({'success': False, 'error': 'Hostel ID required'}), 400
    
    result = user_service.add_to_wishlist(student_id, hostel_id)
    return jsonify(result)


@user_bp.route('/api/wishlist/remove', methods=['DELETE'])
@login_required
def api_remove_from_wishlist():
    """Remove hostel from wishlist"""
    student_id = get_current_student_id()
    data = request.json
    hostel_id = data.get('hostel_id')
    
    if not hostel_id:
        return jsonify({'success': False, 'error': 'Hostel ID required'}), 400
    
    result = user_service.remove_from_wishlist(student_id, hostel_id)
    return jsonify(result)


# ============================================================================
# BOOKING ROUTES
# ============================================================================

@user_bp.route('/bookings')
@login_required
def bookings():
    """My bookings page"""
    if is_new_user():
        return redirect(url_for('user.complete_profile'))
    return render_template('user/bookings.html')


@user_bp.route('/api/bookings')
@login_required
def api_get_bookings():
    """Get user's bookings"""
    student_id = get_current_student_id()
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    result = user_service.get_student_bookings(student_id, status, page, per_page)
    return jsonify(result)

@user_bp.route('/api/bookings/<int:booking_id>')
@login_required
def api_get_booking_details(booking_id):
    """Get booking details"""
    student_id = get_current_student_id()
    
    result = user_service.get_booking_details(booking_id, student_id)
    return jsonify(result)

@user_bp.route('/book/<int:hostel_id>')
@login_required
def book_hostel_page(hostel_id):
    """Booking page for a hostel"""
    BOOKING_ID = request.args.get('booking_id',None)
    return render_template('user/booking.html', hostel_id=hostel_id,BOOKING_ID=BOOKING_ID)


@user_bp.route('/api/bookings/create', methods=['POST'])
@login_required
def api_create_booking():
    """Create a new booking"""
    student_id = get_current_student_id()
    data = request.json
    
    result = user_service.create_booking(
        student_id=student_id,
        hostel_id=data.get('hostel_id'),
        check_in_date=datetime.fromisoformat(data.get('check_in_date')).date(),
        check_out_date=datetime.fromisoformat(data.get('check_out_date')).date() if data.get('check_out_date') else None,
        advance_amount=data.get('advance_amount'),
        offer_code=data.get('offer_code')
    )
    
    return jsonify(result)

@user_bp.route('/api/bookings/reserve', methods=['POST'])
@login_required
def api_reserve_booking():
    """Create a new booking"""
    student_id = get_current_student_id()
    data = request.json
    
    result = user_service.reserve_booking(
        student_id=student_id,
        hostel_id=data.get('hostel_id'),
        check_in_date=datetime.fromisoformat(data.get('check_in_date')).date(),
        check_out_date=datetime.fromisoformat(data.get('check_out_date')).date() if data.get('check_out_date') else None,
        advance_amount=data.get('advance_amount'),
        offer_code=data.get('offer_code')
    )
    
    return jsonify(result)

@user_bp.route('/api/bookings/<int:booking_id>/payment/initiate', methods=['POST'])
@login_required
def api_initiate_payment(booking_id):
    """Initiate payment for booking"""
    data = request.json
    payment_method = data.get('payment_method', 'razorpay')
    useWallet = data.get('useWallet',False)
        
    result = user_service.initiate_payment(booking_id, payment_method,useWallet=useWallet)
    return jsonify(result)


@user_bp.route('/api/bookings/payment/confirm', methods=['POST'])
@login_required
def api_confirm_payment():
    """Confirm payment completion"""
    data = request.json
    
    result = user_service.confirm_payment(
        transaction_uuid=data.get('booking_id'),
        payment_gateway_id=data.get('payment_gateway_id'),
        payment_gateway_order_id=data.get('payment_gateway_order_id'),
        payment_gateway_signature=data.get('payment_gateway_signature'),
        payment_method=data.get('payment_method')
    )
    
    return jsonify(result)


@user_bp.route('/api/bookings/<int:booking_id>/cancel', methods=['POST'])
@login_required
def api_cancel_booking(booking_id):
    """Cancel booking"""
    student_id = get_current_student_id()
    data = request.json
    reason = data.get('reason', 'Cancelled by user')
    
    result = user_service.cancel_booking_by_student(booking_id, student_id, reason)
    return jsonify(result)

@user_bp.route('/viewBooking/<int:booking_id>', methods=['GET'])
@login_required
def view_booking(booking_id):
    """View booking"""
    return render_template("user/booking-detail.html",booking_id=booking_id)
# ============================================================================
# REVIEW ROUTES
# ============================================================================

@user_bp.route('/api/reviews/submit', methods=['POST'])
@login_required
def api_submit_review():
    """Submit a review for a hostel"""
    student_id = get_current_student_id()
    data = request.json
    
    result = user_service.submit_review(
        student_id=student_id,
        hostel_id=data.get('hostel_id'),
        rating=data.get('rating'),
        review_text=data.get('review_text'),
        cleanliness_rating=data.get('cleanliness_rating'),
        food_rating=data.get('food_rating'),
        staff_rating=data.get('staff_rating'),
        location_rating=data.get('location_rating')
    )
    
    return jsonify(result)


# ============================================================================
# WALLET & REFERRAL ROUTES
# ============================================================================

@user_bp.route('/wallet')
@login_required
def wallet():
    """Wallet page"""
    if is_new_user():
        return redirect(url_for('user.complete_profile'))
    return render_template('user/wallet.html')


@user_bp.route('/api/wallet')
@login_required
def api_get_wallet():
    """Get wallet details"""
    student_id = get_current_student_id()
    result = user_service.get_wallet_details(student_id)
    return jsonify(result)


@user_bp.route('/referral')
@login_required
def referral():
    """Referral page"""
    if is_new_user():
        return redirect(url_for('user.complete_profile'))
    return render_template('user/referral.html')


@user_bp.route('/api/referral/stats')
@login_required
def api_referral_stats():
    """Get referral statistics"""
    student_id = get_current_student_id()
    result = user_service.get_referral_stats(student_id)
    return jsonify(result)


# ============================================================================
# NOTIFICATION ROUTES
# ============================================================================

@user_bp.route('/api/notifications')
@login_required
def api_get_notifications():
    """Get user notifications"""
    student_id = get_current_student_id()
    unread_only = request.args.get('unread_only', 'false') == 'true'
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    result = user_service.get_notifications(student_id, unread_only, page, per_page)
    return jsonify(result)


@user_bp.route('/api/notifications/<int:notification_id>/mark-read', methods=['POST'])
@login_required
def api_mark_notification_read(notification_id):
    """Mark notification as read"""
    student_id = get_current_student_id()
    result = user_service.mark_notification_read(notification_id, student_id)
    return jsonify(result)


@user_bp.route('/api/notifications/mark-all-read', methods=['POST'])
@login_required
def api_mark_all_notifications_read():
    """Mark all notifications as read"""
    student_id = get_current_student_id()
    result = user_service.mark_all_notifications_read(student_id)
    return jsonify(result)


# ============================================================================
# UTILITY ROUTES
# ============================================================================

@user_bp.route('/api/check-session')
def api_check_session():
    """Check if user is logged in"""
    if 'student_id' in session:
        return jsonify({
            'logged_in': True,
            'student_id': session['student_id'],
            'student_name': session.get('student_name', 'User')
        })
    return jsonify({'logged_in': False})


@user_bp.route('/about')
def about():
    """About page"""
    return render_template('user/about.html')


@user_bp.route('/contact')
def contact():
    """Contact page"""
    return render_template('user/contact.html')


@user_bp.route('/terms')
def terms():
    """Terms and conditions"""
    return render_template('user/terms.html')


@user_bp.route('/privacy')
def privacy():
    """Privacy policy"""
    return render_template('user/privacy.html')


@user_bp.route('/settings')
@login_required
def settings():
    """Settings page"""
    if is_new_user():
        return redirect(url_for('user.complete_profile'))
    return render_template('user/settings.html')

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@user_bp.errorhandler(404)
def not_found(error):
    """404 error handler"""
    if request.path.startswith('/api/'):
        return jsonify({'success': False, 'error': 'Not found'}), 404
    return render_template('user/404.html'), 404


@user_bp.errorhandler(500)
def internal_error(error):
    """500 error handler"""
    if request.path.startswith('/api/'):
        return jsonify({'success': False, 'error': 'Internal server error'}), 500
    return render_template('user/500.html'), 500