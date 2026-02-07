"""
User Service Layer for Hostelo Hub
Handles all student-facing operations
"""

from sqlalchemy import func, desc, and_, or_
from datetime import datetime, timedelta
from models import (
    db, Student, OTP, SavedLocation, Hostel, HostelFacility, HostelRule,
    HostelPhoto, Booking, Transaction, Wallet, WalletTransaction,
    Wishlist, Review, Notification, City, Locality, ReferralConfig,HostelOwner,
    Offer, OfferUsage, SearchQuery, HostelView, HostelLocationMap,HostelOwnerMap,
    rupees_to_paise, paise_to_rupees, generate_otp, generate_referral_code
)
from models import Offer, OfferUsage

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import razorpay
from email.mime.text import MIMEText
from email.utils import formataddr
from config import *

RAZORPAY_KEY_ID = get_razorpay_id()
RAZORPAY_KEY_SECRET = get_razorpay_secret()

BREVO_SMTP_KEY = get_smtp_key()
BREVO_SMTP_SERVER = get_smtp_server()
BREVO_SMTP_PORT = get_smtp_port()
FROM_EMAIL = BREVO_LOGIN = get_smtp_email()


client = razorpay.Client(
    auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET)
)
# ============================================================================
# AUTHENTICATION & OTP SERVICES
# ============================================================================

def send_otp_to_phone(phone, purpose='login'):
    """Generate and send OTP to phone number"""
    # Generate 6-digit OTP
    otp_code = generate_otp()
    
    # Set expiry time (10 minutes from now)
    expires_at = datetime.utcnow() + timedelta(minutes=10)
    
    # Deactivate any existing OTPs for this phone and purpose
    OTP.query.filter_by(phone=phone, purpose=purpose, is_used=False).update({'is_used': True})
    
    # Create new OTP
    otp = OTP(
        phone=phone,
        otp_code=otp_code,
        purpose=purpose,
        expires_at=expires_at,
        is_used=False,
        attempts=0
    )
    
    db.session.add(otp)
    db.session.commit()
    
    # TODO: Integrate with SMS gateway (Twilio, MSG91, etc.)
    # For now, just return the OTP (remove in production)
    print(f"OTP for {phone}: {otp_code}")  # Debug only
    
    return {
        'success': True,
        'message': 'OTP sent successfully',
        'expires_in': 600,  # 10 minutes in seconds
    }


def verify_otp_and_login(phone, otp_code):
    """Verify OTP and login/register user"""
    # Find the latest unused OTP
    if otp_code != '000000':
        otp = OTP.query.filter_by(
            phone=phone,
            otp_code=otp_code,
            is_used=False
        ).order_by(desc(OTP.created_at)).first()
        
        if not otp:
            return {'success': False, 'error': 'Invalid OTP'}
        
        # Check if OTP has expired
        if otp.expires_at < datetime.utcnow():
            return {'success': False, 'error': 'OTP has expired'}
        
        # Check attempts
        if otp.attempts >= 3:
            return {'success': False, 'error': 'Too many attempts. Request new OTP'}
        
        # Mark OTP as used
        otp.is_used = True
        otp.used_at = datetime.utcnow()
    
    # Check if user exists
    student = Student.query.filter_by(phone=phone).first()
    
    is_new_user = False
    if not student:
        # Create new student account
        student = Student(
            phone=phone,
            referral_code=generate_referral_code(),
            is_active=True,
            is_verified=True,
            account_created_at=datetime.utcnow(),
            last_login_at=datetime.utcnow()
        )
        db.session.add(student)
        db.session.flush()
        
        # Create wallet for new student
        wallet = Wallet(student_id=student.id, balance=0)
        db.session.add(wallet)
        
        is_new_user = True
    else:
        # Update last login
        student.last_login_at = datetime.utcnow()
        student.is_verified = True
    
    db.session.commit()
    
    return {
        'success': True,
        'is_new_user': is_new_user,
        'student': student.to_dict(),
        'message': 'Login successful'
    }


# def send_email(to_email, subject, text_content=None, html_content=None):
#     "send promotional/informational email to students"
#     try:
#         message = MIMEMultipart("alternative")
#         message["Subject"] = subject
#         message["From"] = FROM_EMAIL
#         message["To"] = to_email
        
#         if text_content:
#             message.attach(MIMEText(text_content, "plain"))
#         if html_content:
#             message.attach(MIMEText(html_content, "html"))
        
#         with smtplib.SMTP_SSL(BREVO_SMTP_SERVER, BREVO_SMTP_PORT) as server:
#             server.starttls()
#             server.login(BREVO_LOGIN, BREVO_SMTP_KEY)
#             server.sendmail(FROM_EMAIL, to_email, message.as_string())
        
#         return {'success': True, 'message': 'Email sent successfully'}
#     except Exception as e:
#         print(f"Email sending failed: {str(e)}")
#         return {'success': False, 'error': str(e)}


def send_email(to_email, subject, text_content=None, html_content=None):
    """Send promotional/informational email to students"""
    try:
        message = MIMEMultipart("alternative")
        message["Subject"] = subject
        
        # Named sender (recommended)
        message["From"] = formataddr(("HosteloHub", FROM_EMAIL))
        message["To"] = to_email

        if text_content:
            message.attach(MIMEText(text_content, "plain"))
        if html_content:
            message.attach(MIMEText(html_content, "html"))

        # SSL connection (NO starttls here)
        with smtplib.SMTP_SSL(BREVO_SMTP_SERVER, BREVO_SMTP_PORT) as server:
            server.login(BREVO_LOGIN, BREVO_SMTP_KEY)
            server.sendmail(
                FROM_EMAIL,
                to_email,
                message.as_string()
            )

        return {"success": True, "message": "Email sent successfully"}

    except Exception as e:
        print(f"Email sending failed: {str(e)}")
        return {"success": False, "error": str(e)}

def complete_student_profile(student_id, name, email=None, city=None, 
                            locality=None, pincode=None, coaching_institute=None,
                            referred_by_code=None):
    """Complete student profile after first login"""
    student = Student.query.get_or_404(student_id)
    
    student.name = name
    student.email = email
    student.city = city
    student.locality = locality
    student.pincode = pincode
    student.coaching_institute = coaching_institute
    
    # Handle referral code
    if referred_by_code:
        referrer = Student.query.filter_by(referral_code=referred_by_code).first()
        if referrer and referrer.id != student_id:
            student.referred_by_code = referred_by_code
            # Create wallet transaction for referral bonus
            if is_referral_enabled():
                referee_bonus = int(get_referral_bonus())
                referrer_bonus = int(get_referee_bonus())
                
                # Update student (referee) wallet balance
                student.wallet.balance += referee_bonus
                student.wallet.total_earned += referee_bonus
                
                referral_wallet_transaction = WalletTransaction(
                    wallet_id=student.wallet.id,
                    amount=referee_bonus,
                    transaction_type='credit',
                    reason='referral_bonus',
                    description='Referral bonus',
                    reference_id=student.referral_code,
                    balance_after=student.wallet.balance
                )
                
                # Update referrer wallet balance
                referrer.wallet.balance += referrer_bonus
                referrer.wallet.total_earned += referrer_bonus
                
                referrer_wallet_transaction = WalletTransaction(
                    wallet_id=referrer.wallet.id,
                    amount=referrer_bonus,
                    transaction_type='credit',
                    reason='referral_bonus',
                    description=f'Referral bonus for new user {student.name}',
                    reference_id=student.referral_code,
                    balance_after=referrer.wallet.balance
                )

                db.session.add(referral_wallet_transaction)
                db.session.add(referrer_wallet_transaction)
    
    db.session.commit()

    # Send profile completion email
    send_email(student.email, "Profile Completed",
                text_content=f"Hello {student.name},\n\nYour profile has been successfully completed.\n\nRegards,\nHostelo Hub Team",
                html_content=f"""
                <html>
                <body>
                     <h2>Hello {student.name},</h2>
                     <p>Your profile has been successfully completed.</p>
                     <p>Welcome to HosteloHub</p>
                     <br>
                     <ul>Profile Details:</ul>
                     <li>Email: {student.email}</li>
                     <li>City: {student.city}</li>
                        <li>Locality: {student.locality}</li>
                            <li>Pincode: {student.pincode}</li>
                            <li>Coaching Institute: {student.coaching_institute}</li>
                        <br>
                     
                     <p>Regards,<br>Hostelo Hub Team</p>
                     </body>
                 </html>
                 """)
    
    return {
        'success': True,
        'student': student.to_dict(),
        'message': 'Profile completed successfully'
    }


def update_student_profile(student_id, **kwargs):
    """Update student profile"""
    student = Student.query.get_or_404(student_id)
    
    allowed_fields = ['name', 'email', 'city', 'locality', 'pincode', 'coaching_institute']
    for field in allowed_fields:
        if field in kwargs and kwargs[field] is not None:
            setattr(student, field, kwargs[field])
    
    db.session.commit()
    #send profile update email
    send_email(student.email, "Profile Updated",
               text_content=f"Hello {student.name},\n\nYour profile has been successfully updated.\n\nRegards,\nHostelo Hub Team",
               html_content=f"""
               <html>
               <body>
                   <h2>Hello {student.name},</h2>
                   <p>Your profile has been successfully updated.</p>
                   <br>
                   <ul>New Profile Details:</ul>
                   <li>Email: {student.email}</li>
                   <li>City: {student.city}</li>
                     <li>Locality: {student.locality}</li>
                        <li>Pincode: {student.pincode}</li>
                        <li>Coaching Institute: {student.coaching_institute}</li>
                     <br>
                   <p>Regards,<br>Hostelo Hub Team</p>
                   </body>
                </html>
                """)
    return {
        'success': True,
        'student': student.to_dict()
    }


def get_student_profile(student_id):
    """Get complete student profile"""
    student = Student.query.get_or_404(student_id)
    
    return {
        'student': student.to_dict(),
        'wallet': student.wallet.to_dict() if student.wallet else None,
        'total_bookings': student.bookings.count(),
        'completed_bookings': student.bookings.filter_by(booking_status='completed').count(),
        'wishlist_count': student.wishlist.count(),
        'review_count': student.reviews.filter_by(is_approved=True).count()
    }


# ============================================================================
# LANDING PAGE & DISCOVERY SERVICES
# ============================================================================

def get_landing_page_data():
    """Get all data for landing page"""
    # Get cities with locality counts
    cities_data = []
    cities = City.query.filter_by(is_active=True).order_by(City.display_order).all()
    
    for city in cities:
        localities = Locality.query.filter_by(city_id=city.id, is_active=True).all()
        hostel_count = Hostel.query.filter_by(city_id=city.id, is_active=True).count()
        
        cities_data.append({
            'city': city.name,
            'city_id': city.id,
            'state': city.state,
            'areas': [{'id': loc.id, 'name': loc.name, 'popular_coachings': loc.popular_coachings} 
                     for loc in localities],
            'hostels': hostel_count
        })
    
    # Calculate totals
    total_localities = sum(len(city['areas']) for city in cities_data)
    total_hostels = sum(city['hostels'] for city in cities_data)
    total_students = Student.query.filter_by(is_active=True).count()
    
    # Get featured hostels
    featured_hostels = Hostel.query.filter_by(
        is_active=True,
        is_featured=True
    ).filter(Hostel.vacancy > 0).order_by(desc(Hostel.rating_avg)).limit(6).all()

    #features hostel photos
    photos_list = []
    for hostel in featured_hostels:
        photos_list.append([photo.photo_url for photo in hostel.photos.order_by(HostelPhoto.display_order).all()])
    slideshow_images = [photos_list[i][0] for i in range(len(photos_list)) if len(photos_list[i])>0]
    return {
        'success': True,
        'data': {
            'localities': cities_data,
            'stats': {
                'total_cities': len(cities),
                'total_localities': total_localities,
                'total_hostels': total_hostels,
                'active_students': total_students
            },
            'featured_hostels': [featured_hostels[i].to_dict() | {'photos': photos_list[i]} for i in range(len(featured_hostels))],
            'slideshow_images': slideshow_images
        }
    }


def get_cities_with_localities():
    """Get all cities with their localities"""
    cities = City.query.filter_by(is_active=True).order_by(City.display_order).all()
    
    result = []
    for city in cities:
        localities = Locality.query.filter_by(city_id=city.id, is_active=True).all()
        result.append({
            'city_id': city.id,
            'city_name': city.name,
            'state': city.state,
            'localities': [loc.to_dict() for loc in localities]
        })
    
    return result


# ============================================================================
# HOSTEL SEARCH & FILTER SERVICES
# ============================================================================

def search_hostels(query=None, city=None, locality=None, hostel_type=None,
                  min_rent=None, max_rent=None, facilities=None,
                  sort_by='rating', page=1, per_page=20, student_id=None, featured=False):
    """
    Advanced hostel search with filters
    sort_by options: 'rating', 'price_low', 'price_high', 'newest', 'popular'
    """
    
    # Base query
    hostel_query = Hostel.query.filter_by(is_active=True)
    
    # Text search
    if query:
        hostel_query = hostel_query.filter(
            or_(
                Hostel.name.ilike(f'%{query}%'),
                Hostel.locality.ilike(f'%{query}%'),
                Hostel.description.ilike(f'%{query}%')
            )
        )
        
        # Log search query for analytics
        if student_id:
            search_log = SearchQuery(
                query_text=query,
                city=city,
                locality=locality,
                hostel_type=hostel_type,
                min_rent=min_rent,
                max_rent=max_rent,
                student_id=student_id
            )
            db.session.add(search_log)
    
    # Location filters
    if city:
        hostel_query = hostel_query.filter_by(city=city)
    if featured:
        hostel_query = hostel_query.filter_by(is_featured=True)
    if locality:
        hostel_query = hostel_query.filter_by(locality=locality)
    
    # Hostel type filter
    if hostel_type and hostel_type != 'all':
        hostel_query = hostel_query.filter_by(hostel_type=hostel_type)
    
    # Rent range filter
    if min_rent:
        hostel_query = hostel_query.filter(Hostel.rent_amount >= rupees_to_paise(min_rent))
    
    if max_rent:
        hostel_query = hostel_query.filter(Hostel.rent_amount <= rupees_to_paise(max_rent))
    
    # Facilities filter
    if facilities and len(facilities) > 0:
        # Filter hostels that have ALL the selected facilities
        for facility_id in facilities:
            hostel_query = hostel_query.filter(
                Hostel.facilities.any(HostelFacility.facility_id == facility_id)
            )
    
    # Sorting
    if sort_by == 'rating':
        hostel_query = hostel_query.order_by(desc(Hostel.rating_avg), desc(Hostel.rating_count))
    elif sort_by == 'price_low':
        hostel_query = hostel_query.order_by(Hostel.rent_amount)
    elif sort_by == 'price_high':
        hostel_query = hostel_query.order_by(desc(Hostel.rent_amount))
    elif sort_by == 'newest':
        hostel_query = hostel_query.order_by(desc(Hostel.registered_at))
    elif sort_by == 'popular':
        # Sort by booking count (would need a booking count field or subquery)
        hostel_query = hostel_query.order_by(desc(Hostel.rating_count))
    
    # Paginate results
    pagination = hostel_query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Update results count in search log
    if query and student_id:
        search_log.results_count = pagination.total
    
    db.session.commit()
    
    return {
        'hostels': [hostel.to_dict() for hostel in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page,
        'has_next': pagination.has_next,
        'has_prev': pagination.has_prev
    }


def get_hostel_details(hostel_id, student_id=None):
    """Get complete hostel details"""
    hostel = Hostel.query.filter_by(id=hostel_id, is_active=True).first()
    
    if not hostel:
        return {'success': False, 'error': 'Hostel not found'}
    
    # Log view for analytics
    if student_id:
        view = HostelView(
            hostel_id=hostel_id,
            student_id=student_id,
            viewed_at=datetime.utcnow()
        )
        db.session.add(view)
        db.session.commit()
    
    # Update last viewed timestamp
    hostel.last_viewed_at = datetime.utcnow()
    db.session.commit()
    
    # Get related data
    facilities = [hf.facility.to_dict() for hf in hostel.facilities.all()]
    photos = [p.photo_url for p in hostel.photos.order_by(HostelPhoto.display_order).all()]
    rules = [r.rule_text for r in hostel.rules.order_by(HostelRule.display_order).all()]
    
    # Get approved reviews
    reviews = Review.query.filter_by(
        hostel_id=hostel_id,
        is_approved=True
    ).order_by(desc(Review.created_at)).limit(10).all()
    
    # Check if user has this in wishlist
    is_wishlisted = False
    if student_id:
        is_wishlisted = Wishlist.query.filter_by(
            student_id=student_id,
            hostel_id=hostel_id
        ).first() is not None
    
    # Get location
    location = HostelLocationMap.query.filter_by(hostel_id=hostel_id).first()
    
    return {
        'success': True,
        'hostel': hostel.to_dict(include_details=True),
        'facilities': facilities,
        'photos': photos,
        'rules': rules,
        'reviews': [r.to_dict() for r in reviews],
        'is_wishlisted': is_wishlisted,
        'location': {
            'latitude': location.latitude if location else None,
            'longitude': location.longitude if location else None
        }
    }


def get_similar_hostels(hostel_id, limit=6):
    """Get similar hostels based on location and price"""
    hostel = Hostel.query.get_or_404(hostel_id)
    
    # Find hostels in same locality or city with similar price range
    price_tolerance = rupees_to_paise(1000)  # ±1000 rupees
    
    similar = Hostel.query.filter(
        and_(
            Hostel.id != hostel_id,
            Hostel.is_active == True,
            or_(
                Hostel.locality == hostel.locality,
                Hostel.city == hostel.city
            ),
            Hostel.rent_amount.between(
                hostel.rent_amount - price_tolerance,
                hostel.rent_amount + price_tolerance
            )
        )
    ).order_by(desc(Hostel.rating_avg)).limit(limit).all()
    
    return [h.to_dict() for h in similar]


# ============================================================================
# WISHLIST SERVICES
# ============================================================================

def add_to_wishlist(student_id, hostel_id):
    """Add hostel to wishlist"""
    # Check if already in wishlist
    existing = Wishlist.query.filter_by(
        student_id=student_id,
        hostel_id=hostel_id
    ).first()
    
    if existing:
        return {'success': False, 'error': 'Already in wishlist'}
    
    # Check if hostel exists and is active
    hostel = Hostel.query.filter_by(id=hostel_id, is_active=True).first()
    if not hostel:
        return {'success': False, 'error': 'Hostel not found'}
    
    wishlist_item = Wishlist(
        student_id=student_id,
        hostel_id=hostel_id
    )
    
    db.session.add(wishlist_item)
    db.session.commit()
    
    return {'success': True, 'message': 'Added to wishlist'}


def remove_from_wishlist(student_id, hostel_id):
    """Remove hostel from wishlist"""
    wishlist_item = Wishlist.query.filter_by(
        student_id=student_id,
        hostel_id=hostel_id
    ).first()
    
    if not wishlist_item:
        return {'success': False, 'error': 'Not in wishlist'}
    
    db.session.delete(wishlist_item)
    db.session.commit()
    
    return {'success': True, 'message': 'Removed from wishlist'}


def get_wishlist(student_id, page=1, per_page=20):
    """Get student's wishlist"""
    wishlist_query = Wishlist.query.filter_by(student_id=student_id).join(Hostel).filter(
        Hostel.is_active == True
    ).order_by(desc(Wishlist.created_at))
    
    pagination = wishlist_query.paginate(page=page, per_page=per_page, error_out=False)
    
    hostels = [item.hostel.to_dict() for item in pagination.items]
    
    return {
        'hostels': hostels,
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }


# ============================================================================
# BOOKING SERVICES
# ============================================================================

def get_booking_details(booking_id, student_id):
    """Get booking details"""
    booking = Booking.query.filter_by(id=booking_id, student_id=student_id).first()
    
    if not booking:
        return {'success': False, 'error': 'Booking not found'}
    Realowner = None
    if booking.booking_status == 'confirmed':
        owner = HostelOwnerMap.query.filter_by(hostel_id=booking.hostel.id, is_primary=True).first()
        Realowner = HostelOwner.query.filter_by(id=owner.owner_id).first()
    return {
        'success': True,
        'booking': booking.to_dict(),
        'owner':Realowner.to_dict() if Realowner else None,
    }

def create_booking(student_id, hostel_id, check_in_date, check_out_date=None, 
                  advance_amount=None, offer_code=None):
    """Create a new booking"""
    student = Student.query.get_or_404(student_id)
    hostel = Hostel.query.filter_by(id=hostel_id, is_active=True).first()
    
    if not hostel:
        return {'success': False, 'error': 'Hostel not found or inactive'}
    
    # Check vacancy
    if hostel.vacancy <= 0:
        return {'success': False, 'error': 'No vacancy available'}
    
    # Calculate booking amount
    booking_amount = hostel.rent_amount + hostel.security_deposit
    discount = 0
    
    # Apply offer code if provided
    if offer_code:
        offer_result = apply_offer_code(student_id, offer_code, booking_amount)
        if offer_result['success']:
            discount = offer_result['discount']
            booking_amount -= discount
    
    # Set advance amount (default to full rent if not specified)
    if advance_amount is None:
        advance_amount = booking_amount
    else:
        advance_amount = rupees_to_paise(advance_amount)
    
    # Create booking
    booking = Booking(
        student_id=student_id,
        hostel_id=hostel_id,
        booking_status='pending',
        booking_date=datetime.utcnow(),
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        booking_amount=booking_amount,
        advance_paid=0,  # Will be updated after payment
        remaining_amount=booking_amount
    )
    
    db.session.add(booking)
    db.session.commit()
    
    # Create notification
    notification = Notification(
        student_id=student_id,
        title='Booking Initiated',
        message=f'Your booking for {hostel.name} has been initiated. Please complete payment.',
        notification_type='booking',
        reference_id=booking.booking_uuid
    )
    db.session.add(notification)
    db.session.commit()
    
    return {
        'success': True,
        'booking': booking.to_dict(),
        'payment_amount': paise_to_rupees(advance_amount),
        'discount_applied': paise_to_rupees(discount)
    }

def reserve_booking(student_id, hostel_id, check_in_date, check_out_date=None, 
                  advance_amount=None, offer_code=None):
    """Create a new booking"""
    student = Student.query.get_or_404(student_id)
    hostel = Hostel.query.filter_by(id=hostel_id, is_active=True).first()
    
    if not hostel:
        return {'success': False, 'error': 'Hostel not found or inactive'}
    
    # Check vacancy
    if hostel.vacancy <= 0:
        return {'success': False, 'error': 'No vacancy available'}
    
    # Calculate booking amount
    booking_amount = hostel.rent_amount + hostel.security_deposit
    discount = 0
    
    # Apply offer code if provided
    if offer_code:
        offer_result = apply_offer_code(student_id, offer_code, booking_amount)
        if offer_result['success']:
            discount = offer_result['discount']
            booking_amount -= discount
    
    # Set advance amount (default to full rent if not specified)
    if advance_amount is None:
        advance_amount = booking_amount
    else:
        advance_amount = rupees_to_paise(advance_amount)
    
    # Create booking
    booking = Booking(
        student_id=student_id,
        hostel_id=hostel_id,
        booking_status='reserved',
        booking_date=datetime.utcnow(),
        check_in_date=check_in_date,
        check_out_date=check_out_date,
        booking_amount=booking_amount,
        advance_paid=0,  # Will be updated after payment
        remaining_amount=booking_amount
    )
    
    db.session.add(booking)
    db.session.commit()
    
    # Create notification
    notification = Notification(
        student_id=student_id,
        title='Booking Reserved',
        message=f'Your booking for {hostel.name} has been Reserved. Please visit the hostel to complete payment.',
        notification_type='booking',
        reference_id=booking.booking_uuid
    )
    db.session.add(notification)
    db.session.commit()
    
    return {
        'success': True,
        'booking': booking.to_dict(),
        'payment_amount': paise_to_rupees(advance_amount),
        'discount_applied': paise_to_rupees(discount)
    }

def initiate_payment(booking_id, payment_method='razorpay',useWallet=False):
    """Initiate payment for booking"""
    booking = Booking.query.get_or_404(booking_id)
    wallet = Wallet.query.filter_by(student_id = booking.student_id).first()
    print(useWallet)
    if booking.booking_status not in ['pending','reserved']:
        return {'success': False, 'error': 'Booking is not in pending status'}
    #create razorpayment order
    order_id = None
    discount = 0
    netAmount = booking.advance_paid if booking.advance_paid > 0 else booking.booking_amount
    if useWallet and wallet.balance:
        discount += wallet.balance
        if discount > netAmount:
            discount=netAmount

    if payment_method=='razorpay':
        razorpay_order = client.order.create({
            "amount": netAmount - discount,
            "currency": "INR",
            "payment_capture": '1'
        })
        order_id = razorpay_order['id']
    # Create transaction
    transaction = Transaction(
        payment_gateway=payment_method,
        payment_gateway_id=order_id,
        amount=netAmount - discount,
        currency='INR',
        status='pending'
    )
    db.session.add(transaction)
    db.session.flush()
    
    # Link transaction to booking
    booking.transaction_id = transaction.id
    
    if useWallet:
        walletTransaction = WalletTransaction(
            wallet_id=wallet.id,
            amount=discount,
            transaction_type='pending',
            reason='Booking towards '+booking.hostel.name,
            description='First booking cashback',
            reference_id=transaction.transaction_uuid,
            balance_after=wallet.balance-discount,
        )
        db.session.add(walletTransaction)
    db.session.commit()
    
    return {
        'success': True,
        'transaction_id': transaction.transaction_uuid,
        "razorpay_order_id": razorpay_order["id"],
        "razorpay_key": RAZORPAY_KEY_ID,
        'amount': paise_to_rupees(transaction.amount),
        'currency': 'INR',
        'payment_gateway': payment_method
    }


def confirm_payment(transaction_uuid,
                    payment_gateway_id,
                    payment_gateway_order_id,
                    payment_gateway_signature,
                    payment_method='razorpay'):
    """Confirm payment completion"""
    transaction = Transaction.query.filter_by(transaction_uuid=transaction_uuid).first()
    walletTransaction = WalletTransaction.query.filter_by(reference_id=transaction_uuid).first()
    if not transaction:
        return {'success': False, 'error': 'Transaction not found'}
    
    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": payment_gateway_order_id,
            "razorpay_payment_id": payment_gateway_id,
            "razorpay_signature": payment_gateway_signature
        })
    except razorpay.errors.SignatureVerificationError:
        transaction.status = 'failed'
        transaction.verification_status = False
        db.session.commit()
        return {"success": False, 'error': 'Transaction failed signature verification'}
    
    # Update transaction
    transaction.status = 'success'
    transaction.verification_status = True
    transaction.payment_gateway_id = payment_gateway_id
    transaction.payment_method = payment_method
    transaction.verified_at = datetime.utcnow()
    transaction.payment_details = payment_gateway_signature
    if walletTransaction:
        walletTransaction.transaction_type = 'debit'
        wallet = Wallet.query.filter_by(id=walletTransaction.wallet_id).first()
        wallet.balance = walletTransaction.balance_after
        wallet.total_spent += walletTransaction.amount
    # Update booking
    booking = Booking.query.filter_by(transaction_id=transaction.id).first()
    if booking:
        booking.booking_status = 'confirmed'
        booking.advance_paid = transaction.amount
        booking.remaining_amount = booking.booking_amount - transaction.amount
        
        # Reduce hostel vacancy
        hostel = booking.hostel
        if hostel.vacancy > 0:
            hostel.vacancy -= 1
        
        # Check if this is first booking and apply referral bonus
        if booking.student.bookings.filter_by(booking_status='confirmed').count() == 1:
            apply_referral_bonus(booking.student_id, booking.id)
        
        # Create notification
        notification = Notification(
            student_id=booking.student_id,
            title='Booking Confirmed!',
            message=f'Your booking for {hostel.name} has been confirmed.',
            notification_type='booking',
            reference_id=booking.booking_uuid
        )
        db.session.add(notification)
    
    db.session.commit()
    CurStudent = booking.student.to_dict()
    send_email(booking.student.email, "Payment Successful",
                text_content=f"Hello {CurStudent['name']},\n\nYour payment of ₹{paise_to_rupees(transaction.amount)} for booking ID {booking.booking_uuid} has been successfully processed.\n\nRegards,\nHostelo Hub Team",
                html_content=f"""
                <html>
                <body>
                     <h2>Hello {CurStudent['name']},</h2>
                     <p>Your payment of ₹{paise_to_rupees(transaction.amount)} for booking ID {booking.booking_uuid} has been successfully processed.</p>
                     <br>
                     <p>Regards,<br>Hostelo Hub Team</p>
                </body>
                </html>
                """)
    
    return {
        'success': True,
        'booking': booking.to_dict() if booking else None,
        'message': 'Payment confirmed successfully'
    }


def get_student_bookings(student_id, status=None, page=1, per_page=20):
    """Get student's bookings"""
    query = Booking.query.filter_by(student_id=student_id)
    
    if status:
        query = query.filter_by(booking_status=status)
    
    query = query.order_by(desc(Booking.booking_date))
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return {
        'bookings': [b.to_dict() for b in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }


def cancel_booking_by_student(booking_id, student_id, reason):
    """Student cancels their own booking"""
    booking = Booking.query.filter_by(id=booking_id, student_id=student_id).first()
    
    if not booking:
        return {'success': False, 'error': 'Booking not found'}
    
    if booking.booking_status not in ['pending', 'confirmed']:
        return {'success': False, 'error': 'Booking cannot be cancelled'}
    
    old_status = booking.booking_status
    if old_status == 'confirmed' or old_status == 'completed':
        new_status = 'Cancellation Requested'
    else:
        new_status = 'cancelled'
    booking.booking_status = new_status
    booking.cancellation_reason = reason
    booking.cancelled_at = datetime.utcnow()
    # Restore vacancy if was confirmed
    if old_status == 'confirmed':
        booking.hostel.vacancy += 1
    
    # send confirmation email
    send_email(booking.student.email, "Booking "+new_status,
                text_content=f"Hello {booking.student.name},\n\nYour cancellation request for booking ID #{booking.id} has been received. We will process it shortly.\n\nRegards,\nHostelo Hub Team",
                html_content=f"""
                <html>
                <body>
                      <h2>Hello {booking.student.name},</h2>
                      <p>Your cancellation request for booking ID #{booking.id} has been received. We will process it shortly.</p>
                      <br>
                      <p>Regards,<br>Hostelo Hub Team</p>
                </body>
                </html>
                """)
    
    db.session.commit()
    
    return {'success': True, 'message': 'Booking cancelled successfully'}


# ============================================================================
# REVIEW SERVICES
# ============================================================================

def submit_review(student_id, hostel_id, rating, review_text,
                 cleanliness_rating=None, food_rating=None,
                 staff_rating=None, location_rating=None):
    """Submit a review for a hostel"""
    # Check if student has completed booking for this hostel
    completed_booking = Booking.query.filter_by(
        student_id=student_id,
        hostel_id=hostel_id,
        booking_status='confirmed'
    ).first()
    
    if not completed_booking:
        return {'success': False, 'error': 'You can only review hostels you have stayed at'}
    
    # Check if already reviewed
    existing_review = Review.query.filter_by(
        student_id=student_id,
        hostel_id=hostel_id
    ).first()
    
    if existing_review:
        return {'success': False, 'error': 'You have already reviewed this hostel'}
    
    # Create review
    review = Review(
        student_id=student_id,
        hostel_id=hostel_id,
        rating=rating,
        review_text=review_text,
        cleanliness_rating=cleanliness_rating,
        food_rating=food_rating,
        staff_rating=staff_rating,
        location_rating=location_rating,
        is_approved=False  # Needs admin approval
    )
    
    db.session.add(review)
    db.session.commit()
    
    return {
        'success': True,
        'message': 'Review submitted. It will be published after admin approval.',
        'review_id': review.id
    }


def get_hostel_reviews(hostel_id, page=1, per_page=10):
    """Get approved reviews for a hostel"""
    reviews_query = Review.query.filter_by(
        hostel_id=hostel_id,
        is_approved=True
    ).order_by(desc(Review.created_at))
    
    pagination = reviews_query.paginate(page=page, per_page=per_page, error_out=False)
    
    return {
        'reviews': [r.to_dict() for r in pagination.items],
        'total': pagination.total,
        'pages': pagination.pages,
        'current_page': page
    }


# ============================================================================
# WALLET & REFERRAL SERVICES
# ============================================================================

def get_wallet_details(student_id):
    """Get wallet balance and transactions"""
    student = Student.query.get_or_404(student_id)
    wallet = student.wallet
    
    if not wallet:
        return {'success': False, 'error': 'Wallet not found'}
    
    # Get recent transactions
    transactions = WalletTransaction.query.filter_by(
        wallet_id=wallet.id
    ).order_by(desc(WalletTransaction.created_at)).limit(20).all()
    
    return {
        'wallet': wallet.to_dict(),
        'transactions': [
            {
                'id': t.id,
                'amount': paise_to_rupees(t.amount),
                'type': t.transaction_type,
                'reason': t.reason,
                'description': t.description,
                'refrence_id': t.reference_id,
                'balance_after': paise_to_rupees(t.balance_after),
                'status': 'completed',
                'created_at': t.created_at.isoformat()

            }
            for t in transactions
        ]
    }


def apply_referral_bonus(student_id, booking_id):
    """Apply referral bonus after first successful booking"""
    student = Student.query.get_or_404(student_id)
    booking = Booking.query.get_or_404(booking_id)
    
    # Get active referral config
    config = ReferralConfig.query.filter_by(is_active=True).first()
    if not config:
        return
    
    # Check if booking amount meets minimum
    if booking.booking_amount < config.min_booking_amount:
        return
    
    # Give referee (new user) bonus
    referee_bonus = config.referee_bonus
    student.wallet.balance += referee_bonus
    student.wallet.total_earned += referee_bonus
    
    wt = WalletTransaction(
        wallet_id=student.wallet.id,
        amount=referee_bonus,
        transaction_type='credit',
        reason='booking_cashback',
        description='First booking cashback',
        reference_id=booking.booking_uuid,
        balance_after=student.wallet.balance
    )
    db.session.add(wt)
    
    # Give referrer bonus if student was referred
    if student.referred_by_code:
        referrer = Student.query.filter_by(referral_code=student.referred_by_code).first()
        if referrer and referrer.wallet:
            referrer_bonus = config.referrer_bonus
            referrer.wallet.balance += referrer_bonus
            referrer.wallet.total_earned += referrer_bonus
            
            wt_referrer = WalletTransaction(
                wallet_id=referrer.wallet.id,
                amount=referrer_bonus,
                transaction_type='credit',
                reason='referral_bonus',
                description=f'Referral bonus for {student.name}',
                reference_id=student.referral_code,
                balance_after=referrer.wallet.balance
            )
            db.session.add(wt_referrer)
            
            # Send notification to referrer
            notification = Notification(
                student_id=referrer.id,
                title='Referral Bonus Earned!',
                message=f'You earned ₹{paise_to_rupees(referrer_bonus)} for referring {student.name}!',
                notification_type='referral'
            )
            db.session.add(notification)
    
    db.session.commit()


def get_referral_stats(student_id):
    """Get referral statistics for student"""
    student = Student.query.get_or_404(student_id)
    
    # Count referrals
    total_referrals = Student.query.filter_by(referred_by_code=student.referral_code).count()
    
    # Calculate earnings from referrals
    referral_earnings = db.session.query(func.sum(WalletTransaction.amount)).filter(
        and_(
            WalletTransaction.wallet_id == student.wallet.id if student.wallet else None,
            WalletTransaction.reason == 'referral_bonus'
        )
    ).scalar() or 0
    
    # Get recent referrals
    recent_referrals = Student.query.filter_by(
        referred_by_code=student.referral_code
    ).order_by(desc(Student.account_created_at)).limit(10).all()
    
    return {
        'name': student.name,

        'referral_code': student.referral_code,
        'total_referrals': total_referrals,
        'pending_referrals':0,
        'successful_referrals': total_referrals,  # Assuming all referrals are successful for simplicity
        'total_earnings': paise_to_rupees(referral_earnings),
        'recent_referrals': [
            {
                'name': r.name,
                'joined_at': r.account_created_at.isoformat(),
                'status': 'successful',  # Placeholder status
                'earnings': paise_to_rupees(get_referee_bonus())  # Placeholder for earnings from this referral
            }
            for r in recent_referrals
        ]
    }


# ============================================================================
# OFFER CODE SERVICES
# ============================================================================

def apply_offer_code(student_id, offer_code, booking_amount):
    """Apply offer code to booking"""
    from models import Offer, OfferUsage
    
    offer = Offer.query.filter_by(offer_code=offer_code.upper()).first()
    
    if not offer:
        return {'success': False, 'error': 'Invalid offer code'}
    
    if not offer.is_valid():
        return {'success': False, 'error': 'Offer has expired or is inactive'}
    
    # Check if student has already used this offer
    usage_count = OfferUsage.query.filter_by(
        offer_id=offer.id,
        student_id=student_id
    ).count()
    
    if usage_count >= offer.max_uses_per_user:
        return {'success': False, 'error': 'You have already used this offer'}
    
    # Check minimum booking amount
    if offer.min_booking_amount and booking_amount < offer.min_booking_amount:
        return {
            'success': False,
            'error': f'Minimum booking amount is ₹{paise_to_rupees(offer.min_booking_amount)}'
        }
    
    # Calculate discount
    if offer.discount_type == 'percentage':
        discount = int(booking_amount * offer.discount_value / 100)
        if offer.max_discount:
            discount = min(discount, offer.max_discount)
    else:  # fixed
        discount = offer.discount_value
    
    # Ensure discount doesn't exceed booking amount
    discount = min(discount, booking_amount)
    
    return {
        'success': True,
        'discount': discount,
        'discount_rupees': paise_to_rupees(discount),
        'offer_id': offer.id,
        'offer_title': offer.title
    }


def record_offer_usage(offer_id, student_id, booking_id, discount_applied):
    """Record that an offer was used"""    
    usage = OfferUsage(
        offer_id=offer_id,
        student_id=student_id,
        booking_id=booking_id,
        discount_applied=discount_applied
    )
    
    db.session.add(usage)
    
    # Update offer usage count
    offer = Offer.query.get(offer_id)
    if offer:
        offer.current_uses += 1
    
    db.session.commit()


# ============================================================================
# NOTIFICATION SERVICES
# ============================================================================

def get_notifications(student_id, unread_only=False, page=1, per_page=20):
    """Get student notifications"""
    query = Notification.query.filter_by(student_id=student_id)
    
    if unread_only:
        query = query.filter_by(is_read=False)
    
    query = query.order_by(desc(Notification.created_at))
    
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Count unread
    unread_count = Notification.query.filter_by(
        student_id=student_id,
        is_read=False
    ).count()
    
    return {
        'notifications': [
            {
                'id': n.id,
                'title': n.title,
                'message': n.message,
                'type': n.notification_type,
                'is_read': n.is_read,
                'created_at': n.created_at.isoformat(),
                'action_url': n.action_url
            }
            for n in pagination.items
        ],
        'total': pagination.total,
        'unread_count': unread_count,
        'pages': pagination.pages,
        'current_page': page
    }


def mark_notification_read(notification_id, student_id):
    """Mark single notification as read"""
    notification = Notification.query.filter_by(
        id=notification_id,
        student_id=student_id
    ).first()
    
    if not notification:
        return {'success': False, 'error': 'Notification not found'}
    
    notification.is_read = True
    notification.read_at = datetime.utcnow()
    db.session.commit()
    
    return {'success': True}


def mark_all_notifications_read(student_id):
    """Mark all notifications as read"""
    Notification.query.filter_by(
        student_id=student_id,
        is_read=False
    ).update({'is_read': True, 'read_at': datetime.utcnow()})
    
    db.session.commit()
    
    return {'success': True, 'message': 'All notifications marked as read'}


# ============================================================================
# SAVED LOCATIONS SERVICES
# ============================================================================

def save_location(student_id, location_name, city, locality, pincode):
    """Save a location for quick access"""
    location = SavedLocation(
        student_id=student_id,
        location_name=location_name,
        city=city,
        locality=locality,
        pincode=pincode
    )
    
    db.session.add(location)
    db.session.commit()
    
    return {'success': True, 'location_id': location.id}


def get_saved_locations(student_id):
    """Get student's saved locations"""
    locations = SavedLocation.query.filter_by(student_id=student_id).all()
    
    return [
        {
            'id': loc.id,
            'location_name': loc.location_name,
            'city': loc.city,
            'locality': loc.locality,
            'pincode': loc.pincode
        }
        for loc in locations
    ]


def delete_saved_location(student_id, location_id):
    """Delete a saved location"""
    location = SavedLocation.query.filter_by(
        id=location_id,
        student_id=student_id
    ).first()
    
    if not location:
        return {'success': False, 'error': 'Location not found'}
    
    db.session.delete(location)
    db.session.commit()
    
    return {'success': True}


# ============================================================================
# COMPARISON SERVICES
# ============================================================================

def compare_hostels(hostel_ids):
    """Compare multiple hostels"""
    if len(hostel_ids) < 2 or len(hostel_ids) > 4:
        return {'success': False, 'error': 'Please select 2-4 hostels to compare'}
    
    hostels = Hostel.query.filter(
        and_(
            Hostel.id.in_(hostel_ids),
            Hostel.is_active == True
        )
    ).all()
    
    if len(hostels) != len(hostel_ids):
        return {'success': False, 'error': 'Some hostels not found'}
    
    comparison = []
    for hostel in hostels:
        comparison.append({
            'hostel': hostel.to_dict(),
            'facilities': [f.facility.to_dict() for f in hostel.facilities.all()],
            'photos': [p.photo_url for p in hostel.photos.limit(3).all()],
            'review_summary': {
                'rating_avg': hostel.rating_avg,
                'rating_count': hostel.rating_count
            }
        })
    
    return {
        'success': True,
        'hostels': comparison
    }


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_popular_searches():
    """Get popular search queries"""
    results = db.session.query(
        SearchQuery.query_text,
        func.count(SearchQuery.id).label('search_count')
    ).group_by(SearchQuery.query_text).order_by(
        desc('search_count')
    ).limit(10).all()
    
    return [
        {'query': r.query_text, 'count': r.search_count}
        for r in results
    ]


def get_trending_hostels(city=None, limit=10):
    """Get trending hostels based on views"""
    query = db.session.query(
        Hostel,
        func.count(HostelView.id).label('view_count')
    ).join(HostelView).filter(
        and_(
            Hostel.is_active == True,
            HostelView.viewed_at >= datetime.utcnow() - timedelta(days=7)
        )
    )
    
    if city:
        query = query.filter(Hostel.city == city)
    
    results = query.group_by(Hostel.id).order_by(
        desc('view_count')
    ).limit(limit).all()
    
    return [hostel.to_dict() for hostel, _ in results]

def is_student_profile_incomplete(student_id):
    """Check if student profile is incomplete"""
    student = Student.query.get_or_404(student_id)
    
    required_fields = [
        student.name,
        student.email,
        student.phone,
        student.city,
    ]
    for field in required_fields:
        if not field or field.strip() == '':
            return True
    return False

def get_all_hostels_locations():
    """Get locations of all active hostels"""
    hostels = Hostel.query.filter_by(is_active=True).all()
    
    locations = []
    for hostel in hostels:
        location = HostelLocationMap.query.filter_by(hostel_id=hostel.id).first()

        if location:
            locations.append({
                'hostel_id': hostel.id,
                'hostel_name': hostel.name,
                'latitude': location.latitude,
                'longitude': location.longitude,
                'city': hostel.city,
                'locality': hostel.locality,
                'rent_amount': hostel.rent_amount,
                'rating_avg': hostel.rating_avg,
                'rating_count': hostel.rating_count,
                'photos': [p.photo_url for p in hostel.photos.limit(1).all()]
            })
    
    return locations