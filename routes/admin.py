from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, make_response
from functools import wraps
from datetime import datetime, timedelta
import services.admin_dashboard as admin_service
from models import Booking, Review
from werkzeug.utils import secure_filename
import os
from werkzeug.utils import secure_filename
import os
import shutil, traceback, json
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# ============================================================================
# AUTHENTICATION MIDDLEWARE
# ============================================================================

def admin_required(f):
    """Decorator to require admin login"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin_id' not in session:
            return redirect(url_for('admin.login'))
        return f(*args, **kwargs)
    return decorated_function


# ============================================================================
# AUTHENTICATION ROUTES
# ============================================================================

@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Admin login page"""
    if request.method == 'POST':
        username = request.json.get('username')
        password = request.json.get('password')
        
        # TODO: Implement proper admin authentication
        if username == 'admin' and password == 'admin123':
            session['admin_id'] = 1
            session['admin_name'] = 'Admin'
            return jsonify({"success": True, "redirect": url_for('admin.dashboard')})
        
        return jsonify({"success": False, "message": "Invalid credentials"}), 401
    
    return render_template('admin/login.html')


@admin_bp.route('/logout')
def logout():
    """Admin logout"""
    session.clear()
    return redirect(url_for('admin.login'))


# ============================================================================
# DASHBOARD ROUTES
# ============================================================================

@admin_bp.route('/')
@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    """Main admin dashboard"""
    return render_template('admin/dashboard.html')


# ============================================================================
# API ENDPOINTS FOR DASHBOARD DATA
# ============================================================================

@admin_bp.route('/api/overview')
@admin_required
def api_overview():
    """Get overview statistics"""
    data = admin_service.admin_overview()
    return jsonify(data)


@admin_bp.route('/api/revenue/daily')
@admin_required
def api_revenue_daily():
    """Daily revenue trend"""
    days = request.args.get('days', 30, type=int)
    data = admin_service.revenue_daily_trend(days)
    return jsonify(data)


@admin_bp.route('/api/revenue/monthly')
@admin_required
def api_revenue_monthly():
    """Monthly revenue trend"""
    months = request.args.get('months', 12, type=int)
    data = admin_service.revenue_monthly_trend(months)
    return jsonify(data)


@admin_bp.route('/api/revenue/by-city')
@admin_required
def api_revenue_by_city():
    """Revenue by city"""
    data = admin_service.revenue_by_city()
    return jsonify(data)


@admin_bp.route('/api/revenue/by-hostel')
@admin_required
def api_revenue_by_hostel():
    """Top revenue hostels"""
    limit = request.args.get('limit', 10, type=int)
    data = admin_service.revenue_by_hostel(limit)
    return jsonify(data)


@admin_bp.route('/api/booking-funnel')
@admin_required
def api_booking_funnel():
    """Booking funnel metrics"""
    data = admin_service.booking_funnel_metrics()
    return jsonify(data)


@admin_bp.route('/api/cancellation-reasons')
@admin_required
def api_cancellation_reasons():
    """Cancellation reasons analysis"""
    data = admin_service.cancellation_reasons_analytics()
    return jsonify(data)


@admin_bp.route('/api/payment-dropoff')
@admin_required
def api_payment_dropoff():
    """Payment drop-off analysis"""
    data = admin_service.payment_drop_off_analysis()
    return jsonify(data)


@admin_bp.route('/api/top-hostels/booked')
@admin_required
def api_top_booked_hostels():
    """Most booked hostels"""
    limit = request.args.get('limit', 10, type=int)
    data = admin_service.top_booked_hostels(limit)
    return jsonify(data)


@admin_bp.route('/api/top-hostels/rated')
@admin_required
def api_top_rated_hostels():
    """Top rated hostels"""
    limit = request.args.get('limit', 10, type=int)
    data = admin_service.top_rated_hostels(limit)
    return jsonify(data)


@admin_bp.route('/api/hostels/low-vacancy')
@admin_required
def api_low_vacancy_alerts():
    """Low vacancy alerts"""
    data = admin_service.low_vacancy_alerts()
    return jsonify(data)


@admin_bp.route('/api/hostels/underperforming')
@admin_required
def api_underperforming_hostels():
    """Underperforming hostels"""
    limit = request.args.get('limit', 10, type=int)
    data = admin_service.underperforming_hostels(limit)
    return jsonify(data)


@admin_bp.route('/api/students/signups')
@admin_required
def api_daily_signups():
    """Daily signup trend"""
    days = request.args.get('days', 30, type=int)
    data = admin_service.daily_signup_trend(days)
    return jsonify(data)


@admin_bp.route('/api/students/engagement')
@admin_required
def api_student_engagement():
    """Student engagement metrics"""
    data = admin_service.student_engagement_metrics()
    return jsonify(data)


@admin_bp.route('/api/students/dormant')
@admin_required
def api_dormant_students():
    """Dormant students list"""
    days = request.args.get('days', 30, type=int)
    data = admin_service.dormant_students(days)
    return jsonify(data)


@admin_bp.route('/api/referral/stats')
@admin_required
def api_referral_stats():
    """Referral statistics"""
    data = admin_service.referral_stats()
    return jsonify(data)


@admin_bp.route('/api/referral/config', methods=['GET', 'POST'])
@admin_required
def api_referral_config():
    """Get or update referral config"""
    if request.method == 'GET':
        data = admin_service.get_referral_config()
        return jsonify(data)
    
    # POST - Update config
    data = request.json
    config = admin_service.update_referral_config(
        referrer_bonus=data['referrer_bonus'],
        referee_bonus=data['referee_bonus'],
        min_booking_amount=data['min_booking_amount'],
        max_referrals_per_user=data['max_referrals_per_user'],
        is_active=data.get('is_active', True),
        valid_until=datetime.fromisoformat(data['valid_until']) if data.get('valid_until') else None
    )
    
    return jsonify({"success": True, "config_id": config.id})


@admin_bp.route('/api/wallet/summary')
@admin_required
def api_wallet_summary():
    """Wallet summary"""
    data = admin_service.wallet_summary()
    return jsonify(data)


@admin_bp.route('/api/cities')
@admin_required
def api_city_dashboard():
    """City dashboard"""
    data = admin_service.city_dashboard()
    return jsonify(data)


# ============================================================================
# HOSTEL MANAGEMENT ROUTES
# ============================================================================

@admin_bp.route('/hostels')
@admin_required
def hostels_list():
    """Hostels listing page"""
    return render_template('admin/hostels.html')


@admin_bp.route('/api/hostels')
@admin_required
def api_hostels_list():
    """Get hostels list"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    active_only = request.args.get('active_only', 'false') == 'true'
    city = request.args.get('city')
    sort_by = request.args.get('sort_by', 'registered_at')
    order = request.args.get('order', 'desc')
    
    pagination = admin_service.admin_list_hostels(
        page=page, per_page=per_page, active_only=active_only,
        city=city, sort_by=sort_by, order=order
    )
    
    return jsonify({
        "hostels": [h.to_dict(include_details=False) for h in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page
    })


@admin_bp.route('/hostels/<int:hostel_id>/view')
@admin_required
def hostel_detail_view(hostel_id):
    """View hostel details page"""
    hostel = admin_service.get_hostel_by_id(hostel_id)
    if not hostel:
        return render_template('admin/404.html'), 404
    return render_template('admin/hostel-detail.html', hostel=hostel)


@admin_bp.route('/api/hostels/<int:hostel_id>')
@admin_required
def api_hostel_detail(hostel_id):
    """Get detailed hostel information"""
    hostel = admin_service.get_hostel_by_id(hostel_id)
    if not hostel:
        return jsonify({"error": "Hostel not found"}), 404
    
    return jsonify({
        "hostel": hostel.to_dict(include_details=True),
        "owner_details": [o.owner.to_dict() for o in hostel.owners.all()],
        "booking_count": hostel.bookings.count(),
        "review_count": hostel.reviews.count(),
        "verified_reviews_count": hostel.reviews.filter_by(is_approved=True).count(),
        "total_revenue": admin_service.get_hostel_revenue(hostel_id),
        "recent_bookings": [b.to_dict() for b in hostel.bookings.order_by(Booking.booking_date.desc()).limit(5).all()],
        "recent_reviews": [r.to_dict() for r in hostel.reviews.order_by(Review.created_at.desc()).limit(5).all()]
    })


@admin_bp.route('/api/hostels/<int:hostel_id>/toggle-featured', methods=['POST'])
@admin_required
def api_toggle_featured(hostel_id):
    """Toggle hostel featured status"""
    value = request.json.get('value', False)
    hostel = admin_service.toggle_featured_hostel(hostel_id, value)
    return jsonify({"success": True, "is_featured": hostel.is_featured})


@admin_bp.route('/api/hostels/<int:hostel_id>/toggle-verified', methods=['POST'])
@admin_required
def api_toggle_verified(hostel_id):
    """Toggle hostel verified status"""
    value = request.json.get('value', False)
    hostel = admin_service.toggle_verified_hostel(hostel_id, value)
    return jsonify({"success": True, "is_verified": hostel.is_verified})


@admin_bp.route('/api/hostels/<int:hostel_id>/deactivate', methods=['POST'])
@admin_required
def api_deactivate_hostel(hostel_id):
    """Deactivate hostel"""
    hostel = admin_service.deactivate_hostel(hostel_id)
    return jsonify({"success": True, "is_active": hostel.is_active})


# ============================================================================
# BOOKING MANAGEMENT ROUTES
# ============================================================================

@admin_bp.route('/bookings')
@admin_required
def bookings_list():
    """Bookings listing page"""
    return render_template('admin/bookings.html')


@admin_bp.route('/api/bookings')
@admin_required
def api_bookings_list():
    """Get bookings list"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    status = request.args.get('status')
    city = request.args.get('city')
    
    pagination = admin_service.admin_list_bookings(
        status=status, city=city, page=page, per_page=per_page
    )
    
    return jsonify({
        "bookings": [b.to_dict() for b in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page
    })


@admin_bp.route('/api/bookings/<int:booking_id>')
@admin_required
def api_booking_detail(booking_id):
    """Get detailed booking information"""
    booking = admin_service.get_booking_by_id(booking_id)
    if not booking:
        return jsonify({"error": "Booking not found"}), 404
    
    return jsonify({
        "booking": booking.to_dict(),
        "student_details": booking.student.to_dict() if booking.student else None,
        "payment_details": booking.transaction.to_dict() if booking.transaction else None
    })


@admin_bp.route('/api/bookings/<int:booking_id>/approve', methods=['POST'])
@admin_required
def api_approve_booking(booking_id):
    """Approve booking"""
    booking = admin_service.approve_booking(booking_id)
    return jsonify({"success": True, "status": booking.booking_status})


@admin_bp.route('/api/bookings/<int:booking_id>/cancel', methods=['POST'])
@admin_required
def api_cancel_booking(booking_id):
    """Cancel booking"""
    reason = request.json.get('reason', 'Cancelled by admin')
    booking = admin_service.cancel_booking(booking_id, reason)
    return jsonify({"success": True, "status": booking.booking_status})


# ============================================================================
# REVIEW MANAGEMENT ROUTES
# ============================================================================

@admin_bp.route('/reviews')
@admin_required
def reviews_list():
    """Reviews listing page"""
    return render_template('admin/reviews.html')


@admin_bp.route('/api/reviews/all')
@admin_required
def api_all_reviews():
    """Get all reviews with pagination"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    hostel_id = request.args.get('hostel_id', type=int)
    rating = request.args.get('rating', type=int)
    
    pagination = admin_service.all_reviews(
        page=page, per_page=per_page, hostel_id=hostel_id, rating=rating
    )
    
    reviews = []
    for review in pagination.items:
        reviews.append({
            "id": review.id,
            "student_name": review.student.name if review.student else "Anonymous",
            "student_id": review.student_id,
            "hostel_name": review.hostel.name if review.hostel else "N/A",
            "hostel_id": review.hostel_id,
            "rating": review.rating,
            "review_text": review.review_text,
            "cleanliness_rating": review.cleanliness_rating,
            "food_rating": review.food_rating,
            "staff_rating": review.staff_rating,
            "location_rating": review.location_rating,
            "is_approved": review.is_approved,
            "is_featured": review.is_featured,
            "created_at": review.created_at.isoformat(),
            "approved_at": review.approved_at.isoformat() if review.approved_at else None
        })
    
    return jsonify({
        "reviews": reviews,
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page
    })


@admin_bp.route('/api/reviews/approved')
@admin_required
def api_approved_reviews():
    """Get approved reviews only"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    hostel_id = request.args.get('hostel_id', type=int)
    min_rating = request.args.get('min_rating', 1, type=int)
    
    pagination = admin_service.approved_reviews(
        page=page, per_page=per_page, hostel_id=hostel_id, min_rating=min_rating
    )
    
    reviews = []
    for review in pagination.items:
        reviews.append({
            "id": review.id,
            "student_name": review.student.name if review.student else "Anonymous",
            "hostel_name": review.hostel.name if review.hostel else "N/A",
            "rating": review.rating,
            "review_text": review.review_text,
            "is_featured": review.is_featured,
            "created_at": review.created_at.isoformat(),
            "approved_at": review.approved_at.isoformat()
        })
    
    return jsonify({
        "reviews": reviews,
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page
    })


@admin_bp.route('/api/reviews/pending')
@admin_required
def api_pending_reviews():
    """Get pending reviews"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    pagination = admin_service.pending_reviews(page=page, per_page=per_page)
    
    reviews = []
    for review in pagination.items:
        reviews.append({
            "id": review.id,
            "student_name": review.student.name,
            "hostel_name": review.hostel.name,
            "rating": review.rating,
            "review_text": review.review_text,
            "created_at": review.created_at.isoformat()
        })
    
    return jsonify({
        "reviews": reviews,
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page
    })


@admin_bp.route('/api/reviews/<int:review_id>')
@admin_required
def api_review_detail(review_id):
    """Get detailed review information"""
    review = admin_service.get_review_by_id(review_id)
    if not review:
        return jsonify({"error": "Review not found"}), 404
    
    return jsonify({
        "id": review.id,
        "student_name": review.student.name if review.student else "Anonymous",
        "student_id": review.student_id,
        "hostel_name": review.hostel.name if review.hostel else "N/A",
        "hostel_id": review.hostel_id,
        "rating": review.rating,
        "review_text": review.review_text,
        "cleanliness_rating": review.cleanliness_rating,
        "food_rating": review.food_rating,
        "staff_rating": review.staff_rating,
        "location_rating": review.location_rating,
        "is_approved": review.is_approved,
        "is_featured": review.is_featured,
        "admin_notes": review.admin_notes,
        "created_at": review.created_at.isoformat(),
        "updated_at": review.updated_at.isoformat(),
        "approved_at": review.approved_at.isoformat() if review.approved_at else None
    })


@admin_bp.route('/api/reviews/<int:review_id>/approve', methods=['POST'])
@admin_required
def api_approve_review(review_id):
    """Approve review"""
    notes = request.json.get('notes', '')
    review = admin_service.approve_review(review_id, notes)
    return jsonify({"success": True, "review_id": review.id})


@admin_bp.route('/api/reviews/<int:review_id>/reject', methods=['POST'])
@admin_required
def api_reject_review(review_id):
    """Reject review"""
    reason = request.json.get('reason')
    admin_service.reject_review(review_id, reason)
    return jsonify({"success": True})


@admin_bp.route('/api/reviews/<int:review_id>/feature', methods=['POST'])
@admin_required
def api_feature_review(review_id):
    """Feature/unfeature review"""
    is_featured = request.json.get('is_featured', False)
    review = admin_service.toggle_featured_review(review_id, is_featured)
    return jsonify({"success": True, "is_featured": review.is_featured})


# ============================================================================
# STUDENT MANAGEMENT ROUTES
# ============================================================================

@admin_bp.route('/students')
@admin_required
def students():
    """Students management page"""
    return render_template('admin/students.html')


@admin_bp.route('/api/students')
@admin_required
def api_students_list():
    """Get students list with pagination and filtering"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    city = request.args.get('city')
    is_verified = request.args.get('is_verified')
    is_active = request.args.get('is_active', 'true') == 'true'
    search_query = request.args.get('search')
    sort_by = request.args.get('sort_by', 'account_created_at')
    order = request.args.get('order', 'desc')
    
    pagination = admin_service.admin_list_students(
        page=page, per_page=per_page, city=city, is_verified=is_verified,
        is_active=is_active, search_query=search_query, sort_by=sort_by, order=order
    )
    
    return jsonify({
        "students": [s.to_dict() for s in pagination.items],
        "total": pagination.total,
        "pages": pagination.pages,
        "current_page": page
    })


@admin_bp.route('/api/students/<int:student_id>')
@admin_required
def api_student_detail(student_id):
    """Get detailed student information"""
    student = admin_service.get_student_by_id(student_id)
    if not student:
        return jsonify({"error": "Student not found"}), 404
    
    return jsonify({
        "student": student.to_dict(),
        "booking_count": student.bookings.count(),
        "review_count": student.reviews.count(),
        "wishlist_count": student.wishlist.count(),
        "wallet_balance": student.wallet.to_dict() if student.wallet else None,
        "recent_bookings": [b.to_dict() for b in student.bookings.order_by(Booking.booking_date.desc()).limit(5).all()],
        "referral_stats": admin_service.get_student_referral_stats(student_id)
    })


@admin_bp.route('/api/students/<int:student_id>/verify', methods=['POST'])
@admin_required
def api_verify_student(student_id):
    """Manually verify student"""
    student = admin_service.verify_student(student_id)
    return jsonify({"success": True, "is_verified": student.is_verified})


@admin_bp.route('/api/students/<int:student_id>/deactivate', methods=['POST'])
@admin_required
def api_deactivate_student(student_id):
    """Deactivate student account"""
    reason = request.json.get('reason', '')
    student = admin_service.deactivate_student(student_id, reason)
    return jsonify({"success": True, "is_active": student.is_active})


@admin_bp.route('/api/students/<int:student_id>/reactivate', methods=['POST'])
@admin_required
def api_reactivate_student(student_id):
    """Reactivate student account"""
    student = admin_service.reactivate_student(student_id)
    return jsonify({"success": True, "is_active": student.is_active})


# ============================================================================
# SEARCH & EXPORT ROUTES
# ============================================================================

@admin_bp.route('/api/search')
@admin_required
def api_global_search():
    """Global search"""
    query = request.args.get('q', '')
    if not query:
        return jsonify({"students": [], "hostels": [], "bookings": []})
    
    results = admin_service.admin_global_search(query)
    
    return jsonify({
        "students": [s.to_dict() for s in results['students']],
        "hostels": [h.to_dict() for h in results['hostels']],
        "bookings": [b.to_dict() for b in results['bookings']]
    })


@admin_bp.route('/export/bookings')
@admin_required
def export_bookings():
    """Export bookings to CSV"""
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date or not end_date:
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=30)
    else:
        start_date = datetime.fromisoformat(start_date).date()
        end_date = datetime.fromisoformat(end_date).date()
    
    csv_data = admin_service.export_bookings_csv(start_date, end_date)
    
    response = make_response(csv_data)
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=bookings_{start_date}_to_{end_date}.csv'
    
    return response


@admin_bp.route('/export/hostels')
@admin_required
def export_hostels():
    """Export hostels to CSV"""
    csv_data = admin_service.export_hostels_csv()
    
    response = make_response(csv_data)
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = 'attachment; filename=hostels.csv'
    
    return response


@admin_bp.route('/export/students')
@admin_required
def export_students_csv():
    """Export students to CSV"""
    csv_data = admin_service.export_students_csv()
    
    response = make_response(csv_data)
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = 'attachment; filename=students.csv'
    
    return response


@admin_bp.route('/export/reviews')
@admin_required
def export_reviews():
    """Export reviews to CSV"""
    csv_data = admin_service.export_reviews_csv()
    
    response = make_response(csv_data)
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = 'attachment; filename=reviews.csv'
    
    return response


# ============================================================================
# ANALYTICS PAGES
# ============================================================================

@admin_bp.route('/analytics')
@admin_required
def analytics():
    """Analytics page"""
    return render_template('admin/analytics.html')


@admin_bp.route('/settings')
@admin_required
def settings():
    """Settings page"""
    return render_template('admin/settings.html')


# ============================================================================
# ERROR HANDLING ROUTES
# ============================================================================

@admin_bp.route('/404')
def not_found():
    """404 page"""
    return render_template('admin/404.html'), 404

# ============================================================================
# HOSTEL CREATION & EDITING ROUTES
# ============================================================================

@admin_bp.route('/hostels/add', methods=['GET', 'POST'])
@admin_required
def add_hostel():
    """Add new hostel page"""
    if request.method == 'POST':
        return api_create_hostel()
    return render_template('admin/hostel-form.html', hostel=None)


@admin_bp.route('/hostels/<int:hostel_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_hostel(hostel_id):
    """Edit hostel page"""
    hostel = admin_service.get_hostel_details_by_id(hostel_id)
    print(hostel)
    if not hostel:
        return render_template('admin/404.html'), 404
    
    if request.method == 'POST':
        return api_update_hostel(hostel_id)
    
    return render_template('admin/hostel-form.html', hostel=hostel)


@admin_bp.route('/api/hostels', methods=['POST'])
@admin_required
def api_create_hostel():
    """Create new hostel with photo upload"""
    
    try:
        # Get form data
        name = request.form.get('name')
        hostel_type = request.form.get('hostel_type')
        city_id = request.form.get('city_id', type=int)
        locality_id = request.form.get('locality_id', type=int)
        hostel_address = request.form.get('hostel_address')
        is_verified = request.form.get('is_verified',False,type=bool)
        is_featured = request.form.get('is_featured',False,type=bool)
        rent_amount = request.form.get('rent_amount', type=float)
        security_deposit = request.form.get('security_deposit', 0, type=float)
        rent_type = request.form.get('rent_type', 'monthly')
        total_capacity = request.form.get('total_capacity', 0, type=int)
        description = request.form.get('description')
        short_description = request.form.get('short_description')
        owner_id = request.form.get('owner_id', type=int)
        facilities = json.loads(request.form.get('facilities'))
        rules = json.loads(request.form.get('rules'))
        latitude = request.form.get('latitude', type=float)
        longitude = request.form.get('longitude', type=float)
        # Create hostel first (without photos)
        hostel = admin_service.create_hostel(
            name=name,
            hostel_type=hostel_type,
            city_id=city_id,
            locality_id=locality_id,
            hostel_address=hostel_address,
            rent_amount=rent_amount,
            security_deposit=security_deposit,
            rent_type=rent_type,
            total_capacity=total_capacity,
            description=description,
            short_description=short_description,
            owner_ids=[owner_id],
            facilities=facilities,
            rules=rules,
            is_verified=is_verified,
            is_featured=is_featured
        )
        #set hostel location
        admin_service.set_hostel_location(
            hostel_id=hostel.id,
            latitude=latitude,
            longitude=longitude
        )

        # Handle photo uploads
        photo_urls = []
        if 'photos' in request.files:
            photos = request.files.getlist('photos')
            hostel_photo_dir = os.path.join('static', 'hostels', str(hostel.id))
            
            # Create directory if it doesn't exist
            os.makedirs(hostel_photo_dir, exist_ok=True)
            
            for idx, photo in enumerate(photos, 1):
                if photo and photo.filename:
                    filename = secure_filename(f"image{idx}_{photo.filename}")
                    filepath = os.path.join(hostel_photo_dir, filename)
                    photo.save(filepath)
                    
                    # Store relative URL for database
                    photo_url = f"/static/hostels/{hostel.id}/{filename}"
                    photo_urls.append(photo_url)
                    
                    # Save to database
                    admin_service.add_hostel_photo(
                        hostel_id=hostel.id,
                        photo_url=photo_url,
                        photo_type='general' if idx > 1 else 'cover',
                        display_order=idx
                    )
        
        return jsonify({
            "success": True,
            "hostel_id": hostel.id,
            "photos": photo_urls,
            "message": "Hostel created successfully with photos"
        }), 201
    
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route('/api/hostels/<int:hostel_id>', methods=['PUT'])
@admin_required
def api_update_hostel(hostel_id):
    """Update hostel details with photo management"""
    
    hostel = admin_service.get_hostel_by_id(hostel_id)
    if not hostel:
        return jsonify({"error": "Hostel not found"}), 404
    
    try:
        # Get form data
        name = request.form.get('name')
        hostel_type = request.form.get('hostel_type')
        city_id = request.form.get('city_id', type=int)
        locality_id = request.form.get('locality_id', type=int)
        hostel_address = request.form.get('hostel_address')
        is_verified = request.form.get('is_verified',False,type=bool)
        is_featured = request.form.get('is_featured',False,type=bool)
        rent_amount = request.form.get('rent_amount', type=float)
        security_deposit = request.form.get('security_deposit', 0, type=float)
        rent_type = request.form.get('rent_type', 'monthly')
        total_capacity = request.form.get('total_capacity', 0, type=int)
        description = request.form.get('description')
        short_description = request.form.get('short_description')
        owner_id = request.form.get('owner_id', type=int)
        facilities = json.loads(request.form.get('facilities'))
        rules = json.loads(request.form.get('rules'))
        latitude = request.form.get('latitude', type=float)
        longitude = request.form.get('longitude', type=float)
        
        # Update hostel details
        hostel = admin_service.update_hostel(
            hostel_id=hostel_id,
            name=name,
            hostel_type=hostel_type,
            city_id=city_id,
            locality_id=locality_id,
            hostel_address=hostel_address,
            rent_amount=rent_amount,
            security_deposit=security_deposit,
            rent_type=rent_type,
            total_capacity=total_capacity,
            description=description,
            short_description=short_description,
            owner_ids=[owner_id],
            facilities=facilities,
            rules=rules,
            is_verified=is_verified,
            is_featured=is_featured
        )

        #update hostel location
        admin_service.update_hostel_location(
            hostel_id=hostel_id,
            latitude=latitude,
            longitude=longitude
        )
        
        # Handle photo uploads
        new_photo_urls = []
        
        # Delete existing photos if requested
        delete_photo_ids = request.form.getlist('delete_photos[]')
        if delete_photo_ids:
            admin_service.delete_hostel_photos(hostel_id, delete_photo_ids)
        
        # Upload new photos
        if 'photos' in request.files:
            photos = request.files.getlist('photos')
            hostel_photo_dir = os.path.join('static', 'hostels', str(hostel_id))
            
            # Create directory if it doesn't exist
            os.makedirs(hostel_photo_dir, exist_ok=True)
            
            # Get current photo count
            existing_photos = admin_service.get_hostel_photos(hostel_id)
            start_idx = len(existing_photos) + 1
            
            for idx, photo in enumerate(photos, start_idx):
                if photo and photo.filename:
                    filename = secure_filename(f"image{idx}_{photo.filename}")
                    filepath = os.path.join(hostel_photo_dir, filename)
                    photo.save(filepath)
                    
                    # Store relative URL for database
                    photo_url = f"/static/hostels/{hostel_id}/{filename}"
                    new_photo_urls.append(photo_url)
                    
                    # Save to database
                    admin_service.add_hostel_photo(
                        hostel_id=hostel_id,
                        photo_url=photo_url,
                        photo_type='general',
                        display_order=idx
                    )
        
        return jsonify({
            "success": True,
            "hostel_id": hostel.id,
            "new_photos": new_photo_urls,
            "message": "Hostel updated successfully"
        })
    
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route('/api/hostels/<int:hostel_id>/photos', methods=['GET'])
@admin_required
def api_get_hostel_photos(hostel_id):
    """Get all photos for a hostel"""
    photos = admin_service.get_hostel_photos(hostel_id)
    return jsonify({
        "photos": [p.to_dict() if hasattr(p, 'to_dict') else {
            "id": p.id,
            "photo_url": p.photo_url,
            "photo_type": p.photo_type,
            "display_order": p.display_order
        } for p in photos]
    })


@admin_bp.route('/api/hostels/<int:hostel_id>/photos/<int:photo_id>', methods=['DELETE'])
@admin_required
def api_delete_hostel_photo(hostel_id, photo_id):
    """Delete a specific photo"""
    try:
        admin_service.delete_hostel_photo_by_id(photo_id, hostel_id)
        return jsonify({"success": True, "message": "Photo deleted successfully"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 400


@admin_bp.route('/api/facilities')
@admin_required
def api_get_facilities():
    """Get all facilities for dropdown/selection"""
    facilities = admin_service.get_all_facilities()
    return jsonify({
        "facilities": [f.to_dict() for f in facilities]
    })


@admin_bp.route('/api/cities/<int:city_id>/localities')
@admin_required
def api_get_localities(city_id):
    """Get localities for a city"""
    localities = admin_service.get_localities_by_city(city_id)
    return jsonify({
        "localities": [l.to_dict() for l in localities]
    })

@admin_bp.route('/api/cities/add', methods=['POST'])
@admin_required
def api_add_city():
    response = request.json
    city_name = response['name']
    city_state = response['state']
    city = admin_service.add_city(city_name,city_state)
    return jsonify(city.to_dict())

@admin_bp.route('/api/localities/add', methods=['POST'])
@admin_required
def api_add_locality():
    response = request.json
    locality_name = response['name']
    city_id = response['city_id']
    locality = admin_service.add_locality(city_id,locality_name)
    return jsonify(locality.to_dict()) 

@admin_bp.route('/api/hostel-owners')
@admin_required
def api_get_hostel_owners():
    """Get all hostel owners for selection"""
    owners = admin_service.get_all_hostel_owners()
    return jsonify({
        "owners": [o.to_dict() for o in owners]
    })

@admin_bp.route('/api/hostel-owners/add', methods=['POST'])
@admin_required
def add_hostel_owner():
    """Add new hostel owner"""
    data = request.json
    name = data['owner_name']
    email = data['owner_email']
    phone = data['owner_phone']
    address = data['owner_address']
    bank = data['owner_bank']
    ifsc = data['owner_ifsc']
    owner = admin_service.add_hostel_owner(name, email, phone,address,bank,ifsc)
    return jsonify(owner.to_dict())

@admin_bp.route('/api/cities')
@admin_required
def api_get_cities():
    """Get all cities"""
    cities = admin_service.get_all_cities()
    return jsonify({
        "cities": [c.to_dict() for c in cities]
    })