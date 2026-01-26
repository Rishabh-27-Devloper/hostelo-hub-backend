from sqlalchemy import func, desc, case, and_, or_
from datetime import datetime, timedelta
from models import (
    db,
    Student, Hostel, Booking, Transaction,
    Wallet, WalletTransaction,
    Review, ReferralConfig,Facility,
    City, Locality, HostelOwner, HostelPhoto,HostelOwnerMap,HostelFacility,HostelRule,HostelView,HostelLocationMap
)
import csv
from io import StringIO
from datetime import datetime, timezone

# ============================================================================
# OVERVIEW & METRICS
# ============================================================================

def admin_overview():
    """Enhanced overview with more metrics"""
    today = datetime.utcnow().date()
    last_7_days = today - timedelta(days=7)
    last_30_days = today - timedelta(days=30)
    yesterday = today - timedelta(days=1)

    # Student metrics
    total_students = Student.query.count()
    active_students = Student.query.filter_by(is_active=True).count()
    new_students_30d = Student.query.filter(
        Student.account_created_at >= last_30_days
    ).count()
    new_students_7d = Student.query.filter(
        Student.account_created_at >= last_7_days
    ).count()
    
    # Active users (logged in last 7/30 days)
    active_7d = Student.query.filter(
        Student.last_login_at >= last_7_days
    ).count()
    active_30d = Student.query.filter(
        Student.last_login_at >= last_30_days
    ).count()
    
    # Dormant users (no login in 30 days but active account)
    dormant_users = Student.query.filter(
        and_(
            Student.is_active == True,
            or_(
                Student.last_login_at < last_30_days,
                Student.last_login_at == None
            )
        )
    ).count()

    # Hostel metrics
    total_hostels = Hostel.query.count()
    active_hostels = Hostel.query.filter_by(is_active=True).count()
    featured_hostels = Hostel.query.filter_by(is_featured=True, is_active=True).count()
    verified_hostels = Hostel.query.filter_by(is_verified=True, is_active=True).count()
    
    # Low vacancy alerts (less than 10% available)
    low_vacancy_hostels = Hostel.query.filter(
        and_(
            Hostel.is_active == True,
            Hostel.total_capacity > 0,
            (Hostel.vacancy * 100.0 / Hostel.total_capacity) < 10
        )
    ).count()

    # Booking metrics
    total_bookings = Booking.query.count()
    pending_bookings = Booking.query.filter_by(booking_status="pending").count()
    confirmed_bookings = Booking.query.filter_by(booking_status="confirmed").count()
    completed_bookings = Booking.query.filter_by(booking_status="completed").count()
    cancelled_bookings = Booking.query.filter_by(booking_status="cancelled").count()
    
    # Bookings today
    bookings_today = Booking.query.filter(
        func.date(Booking.booking_date) == today
    ).count()
    
    # Bookings yesterday for comparison
    bookings_yesterday = Booking.query.filter(
        func.date(Booking.booking_date) == yesterday
    ).count()

    # Revenue metrics
    total_revenue = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.status == "success"
    ).scalar() or 0
    
    revenue_30d = db.session.query(func.sum(Transaction.amount)).filter(
        and_(
            Transaction.status == "success",
            Transaction.created_at >= last_30_days
        )
    ).scalar() or 0
    
    revenue_7d = db.session.query(func.sum(Transaction.amount)).filter(
        and_(
            Transaction.status == "success",
            Transaction.created_at >= last_7_days
        )
    ).scalar() or 0

    # Pending reviews
    pending_reviews_count = Review.query.filter_by(is_approved=False).count()

    return {
        "students": {
            "total": total_students,
            "active": active_students,
            "new_30_days": new_students_30d,
            "new_7_days": new_students_7d,
            "active_7_days": active_7d,
            "active_30_days": active_30d,
            "dormant": dormant_users,
            "growth_rate": round((new_students_30d / total_students * 100), 2) if total_students > 0 else 0
        },
        "hostels": {
            "total": total_hostels,
            "active": active_hostels,
            "featured": featured_hostels,
            "verified": verified_hostels,
            "low_vacancy_alerts": low_vacancy_hostels
        },
        "bookings": {
            "total": total_bookings,
            "pending": pending_bookings,
            "confirmed": confirmed_bookings,
            "completed": completed_bookings,
            "cancelled": cancelled_bookings,
            "today": bookings_today,
            "yesterday": bookings_yesterday,
            "change_percent": round(((bookings_today - bookings_yesterday) / bookings_yesterday * 100), 2) if bookings_yesterday > 0 else 0
        },
        "revenue": {
            "total": total_revenue / 100,  # Convert to rupees
            "last_30_days": revenue_30d / 100,
            "last_7_days": revenue_7d / 100,
            "average_booking_value": round((total_revenue / total_bookings), 2) if total_bookings > 0 else 0
        },
        "pending_reviews": pending_reviews_count
    }


# ============================================================================
# REVENUE ANALYTICS
# ============================================================================

def revenue_daily_trend(days=30):
    """Daily revenue trend for last N days"""
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    
    results = db.session.query(
        func.date(Transaction.created_at).label("date"),
        func.sum(Transaction.amount).label("revenue"),
        func.count(Transaction.id).label("transaction_count")
    ).filter(
        and_(
            Transaction.status == "success",
            func.date(Transaction.created_at) >= start_date
        )
    ).group_by(func.date(Transaction.created_at)).order_by("date").all()
    
    return [
        {
            "date": str(r.date),
            "revenue": r.revenue / 100,  # Convert to rupees
            "transaction_count": r.transaction_count
        }
        for r in results
    ]


def revenue_monthly_trend(months=12):
    """Monthly revenue trend"""
    results = db.session.query(
        func.strftime('%Y-%m', Transaction.created_at).label("month"),
        func.sum(Transaction.amount).label("revenue"),
        func.count(Transaction.id).label("transaction_count")
    ).filter(
        Transaction.status == "success"
    ).group_by("month").order_by("month").limit(months).all()
    
    return [
        {
            "month": r.month,
            "revenue": r.revenue / 100,
            "transaction_count": r.transaction_count
        }
        for r in results
    ]


def revenue_by_city():
    """Revenue breakdown by city"""
    results = db.session.query(
        Hostel.city,
        func.sum(Booking.booking_amount).label("total_revenue"),
        func.count(Booking.id).label("booking_count"),
        func.avg(Booking.booking_amount).label("avg_booking_value")
    ).join(Booking).filter(
        Booking.booking_status.in_(["confirmed", "completed"])
    ).group_by(Hostel.city).order_by(desc("total_revenue")).all()
    
    return [
        {
            "city": r.city,
            "total_revenue": r.total_revenue / 100,
            "booking_count": r.booking_count,
            "avg_booking_value": round(r.avg_booking_value / 100, 2)
        }
        for r in results
    ]


def revenue_by_hostel(limit=10):
    """Top revenue generating hostels"""
    results = db.session.query(
        Hostel.id,
        Hostel.name,
        Hostel.city,
        func.sum(Booking.booking_amount).label("total_revenue"),
        func.count(Booking.id).label("booking_count")
    ).join(Booking).filter(
        Booking.booking_status.in_(["confirmed", "completed"])
    ).group_by(Hostel.id).order_by(desc("total_revenue")).limit(limit).all()
    
    return [
        {
            "hostel_id": r.id,
            "hostel_name": r.name,
            "city": r.city,
            "total_revenue": r.total_revenue / 100,
            "booking_count": r.booking_count
        }
        for r in results
    ]


# ============================================================================
# BOOKING FUNNEL & CONVERSION ANALYTICS
# ============================================================================

def booking_funnel_metrics():
    """Booking conversion funnel with drop-off analysis"""
    total_bookings = Booking.query.count()
    pending = Booking.query.filter_by(booking_status="pending").count()
    
    # Bookings with payment (transaction exists and successful)
    paid_bookings = db.session.query(Booking).join(Transaction).filter(
        Transaction.status == "success"
    ).count()
    
    confirmed = Booking.query.filter_by(booking_status="confirmed").count()
    completed = Booking.query.filter_by(booking_status="completed").count()
    cancelled = Booking.query.filter_by(booking_status="cancelled").count()
    
    # Calculate conversion rates
    pending_to_paid_rate = round((paid_bookings / pending * 100), 2) if pending > 0 else 0
    paid_to_confirmed_rate = round((confirmed / paid_bookings * 100), 2) if paid_bookings > 0 else 0
    confirmed_to_completed_rate = round((completed / confirmed * 100), 2) if confirmed > 0 else 0
    cancellation_rate = round((cancelled / total_bookings * 100), 2) if total_bookings > 0 else 0
    
    return {
        "funnel": {
            "total_bookings": total_bookings,
            "pending": pending,
            "paid": paid_bookings,
            "confirmed": confirmed,
            "completed": completed,
            "cancelled": cancelled
        },
        "conversion_rates": {
            "pending_to_paid": pending_to_paid_rate,
            "paid_to_confirmed": paid_to_confirmed_rate,
            "confirmed_to_completed": confirmed_to_completed_rate,
            "overall_completion": round((completed / total_bookings * 100), 2) if total_bookings > 0 else 0
        },
        "drop_offs": {
            "payment_drop_off": pending - paid_bookings,
            "confirmation_drop_off": paid_bookings - confirmed,
            "cancellation_rate": cancellation_rate
        }
    }


def cancellation_reasons_analytics():
    """Analyze cancellation reasons"""
    results = db.session.query(
        Booking.cancellation_reason,
        func.count(Booking.id).label("count")
    ).filter(
        and_(
            Booking.booking_status == "cancelled",
            Booking.cancellation_reason != None
        )
    ).group_by(Booking.cancellation_reason).order_by(desc("count")).all()
    
    total_cancelled = sum(r.count for r in results)
    
    return [
        {
            "reason": r.cancellation_reason,
            "count": r.count,
            "percentage": round((r.count / total_cancelled * 100), 2) if total_cancelled > 0 else 0
        }
        for r in results
    ]


def payment_drop_off_analysis():
    """Analyze payment failures and drop-offs"""
    # Pending bookings without transactions
    no_payment_attempt = Booking.query.filter(
        and_(
            Booking.booking_status == "pending",
            Booking.transaction_id == None
        )
    ).count()
    
    # Failed transactions
    failed_transactions = Transaction.query.filter_by(status="failed").count()
    
    # Payment method wise failure
    payment_failures = db.session.query(
        Transaction.payment_method,
        func.count(Transaction.id).label("count")
    ).filter(
        Transaction.status == "failed"
    ).group_by(Transaction.payment_method).all()
    
    return {
        "no_payment_attempt": no_payment_attempt,
        "failed_transactions": failed_transactions,
        "payment_method_failures": [
            {"method": r.payment_method, "count": r.count}
            for r in payment_failures
        ]
    }


# ============================================================================
# TOP PERFORMING HOSTELS & LEADERBOARDS
# ============================================================================

def top_booked_hostels(limit=10):
    """Most booked hostels"""
    results = db.session.query(
        Hostel.id,
        Hostel.name,
        Hostel.city,
        Hostel.locality,
        func.count(Booking.id).label("booking_count"),
        func.sum(Booking.booking_amount).label("total_revenue")
    ).join(Booking).filter(
        Booking.booking_status.in_(["confirmed", "completed"])
    ).group_by(Hostel.id).order_by(desc("booking_count")).limit(limit).all()
    
    return [
        {
            "rank": idx + 1,
            "hostel_id": r.id,
            "hostel_name": r.name,
            "city": r.city,
            "locality": r.locality,
            "booking_count": r.booking_count,
            "total_revenue": r.total_revenue / 100
        }
        for idx, r in enumerate(results)
    ]


def top_rated_hostels(limit=10):
    """Highest rated hostels"""
    results = Hostel.query.filter(
        and_(
            Hostel.is_active == True,
            Hostel.rating_count >= 5  # At least 5 reviews
        )
    ).order_by(
        desc(Hostel.rating_avg),
        desc(Hostel.rating_count)
    ).limit(limit).all()
    
    return [
        {
            "rank": idx + 1,
            "hostel_id": r.id,
            "hostel_name": r.name,
            "city": r.city,
            "locality": r.locality,
            "rating_avg": round(r.rating_avg, 2),
            "rating_count": r.rating_count,
            "booking_count": r.bookings.filter_by(booking_status="completed").count()
        }
        for idx, r in enumerate(results)
    ]


def low_vacancy_alerts():
    """Hostels with critically low vacancy"""
    results = db.session.query(
        Hostel.id,
        Hostel.name,
        Hostel.city,
        Hostel.locality,
        Hostel.vacancy,
        Hostel.total_capacity,
        ((Hostel.vacancy * 100.0 / Hostel.total_capacity)).label("vacancy_percent")
    ).filter(
        and_(
            Hostel.is_active == True,
            Hostel.total_capacity > 0,
            Hostel.vacancy > 0,
            (Hostel.vacancy * 100.0 / Hostel.total_capacity) < 15
        )
    ).order_by("vacancy_percent").all()
    
    return [
        {
            "hostel_id": r.id,
            "hostel_name": r.name,
            "city": r.city,
            "locality": r.locality,
            "vacancy": r.vacancy,
            "total_capacity": r.total_capacity,
            "vacancy_percent": round(r.vacancy_percent, 2),
            "status": "critical" if r.vacancy_percent < 5 else "low"
        }
        for r in results
    ]


def underperforming_hostels(limit=10):
    """Hostels with low bookings or low ratings"""
    # Hostels active for at least 30 days but low bookings
    cutoff_date = datetime.utcnow() - timedelta(days=30)
    
    results = db.session.query(
        Hostel.id,
        Hostel.name,
        Hostel.city,
        Hostel.registered_at,
        func.count(Booking.id).label("booking_count"),
        Hostel.rating_avg,
        Hostel.rating_count
    ).outerjoin(Booking).filter(
        and_(
            Hostel.is_active == True,
            Hostel.registered_at <= cutoff_date
        )
    ).group_by(Hostel.id).having(
        func.count(Booking.id) < 5
    ).order_by("booking_count").limit(limit).all()
    
    return [
        {
            "hostel_id": r.id,
            "hostel_name": r.name,
            "city": r.city,
            "days_active": (datetime.utcnow() - r.registered_at).days,
            "booking_count": r.booking_count,
            "rating_avg": round(r.rating_avg, 2) if r.rating_avg else 0,
            "rating_count": r.rating_count
        }
        for r in results
    ]


# ============================================================================
# STUDENT ACTIVITY METRICS
# ============================================================================

def daily_signup_trend(days=30):
    """Daily new student signups"""
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)
    
    results = db.session.query(
        func.date(Student.account_created_at).label("date"),
        func.count(Student.id).label("signups")
    ).filter(
        func.date(Student.account_created_at) >= start_date
    ).group_by(func.date(Student.account_created_at)).order_by("date").all()
    
    return [
        {
            "date": str(r.date),
            "signups": r.signups
        }
        for r in results
    ]


def student_engagement_metrics():
    """Student engagement and activity metrics"""
    today = datetime.utcnow().date()
    last_7_days = today - timedelta(days=7)
    last_30_days = today - timedelta(days=30)
    
    total_students = Student.query.filter_by(is_active=True).count()
    
    # Active users
    active_7d = Student.query.filter(
        Student.last_login_at >= last_7_days
    ).count()
    
    active_30d = Student.query.filter(
        Student.last_login_at >= last_30_days
    ).count()
    
    # Students with bookings
    students_with_bookings = db.session.query(
        func.count(func.distinct(Booking.student_id))
    ).filter(
        Booking.booking_status.in_(["confirmed", "completed"])
    ).scalar()
    
    # Students with wishlist
    students_with_wishlist = db.session.query(
        func.count(func.distinct(Student.id))
    ).select_from(Student).join(Student.wishlist).scalar()
    
    # Students who left reviews
    students_with_reviews = db.session.query(
        func.count(func.distinct(Review.student_id))
    ).scalar()
    
    return {
        "total_active_students": total_students,
        "active_7_days": active_7d,
        "active_30_days": active_30d,
        "engagement_rate_7d": round((active_7d / total_students * 100), 2) if total_students > 0 else 0,
        "engagement_rate_30d": round((active_30d / total_students * 100), 2) if total_students > 0 else 0,
        "students_with_bookings": students_with_bookings,
        "booking_conversion": round((students_with_bookings / total_students * 100), 2) if total_students > 0 else 0,
        "students_with_wishlist": students_with_wishlist,
        "students_with_reviews": students_with_reviews
    }


def dormant_students(days_inactive=30):
    """List of dormant students"""
    cutoff_date = datetime.utcnow() - timedelta(days=days_inactive)
    
    results = Student.query.filter(
        and_(
            Student.is_active == True,
            or_(
                Student.last_login_at < cutoff_date,
                Student.last_login_at == None
            )
        )
    ).order_by(desc(Student.account_created_at)).all()
    
    return [
        {
            "student_id": s.id,
            "name": s.name,
            "phone": s.phone,
            "city": s.city,
            "account_created_at": s.account_created_at.isoformat(),
            "last_login_at": s.last_login_at.isoformat() if s.last_login_at else None,
            "days_inactive": (datetime.utcnow() - s.last_login_at).days if s.last_login_at else "Never logged in"
        }
        for s in results
    ]


# ============================================================================
# REFERRAL & WALLET MANAGEMENT
# ============================================================================

def get_referral_config():
    """Get current referral configuration"""
    config = ReferralConfig.query.filter_by(is_active=True).first()
    
    if not config:
        return None
    
    return {
        "id": config.id,
        "referrer_bonus": config.referrer_bonus / 100,
        "referee_bonus": config.referee_bonus / 100,
        "min_booking_amount": config.min_booking_amount / 100,
        "max_referrals_per_user": config.max_referrals_per_user,
        "is_active": config.is_active,
        "valid_from": config.valid_from.isoformat(),
        "valid_until": config.valid_until.isoformat() if config.valid_until else None
    }


def update_referral_config(referrer_bonus, referee_bonus, min_booking_amount, 
                          max_referrals_per_user, is_active=True, valid_until=None):
    """Update or create referral configuration"""
    # Deactivate all existing configs
    ReferralConfig.query.update({"is_active": False})
    
    # Create new config
    config = ReferralConfig(
        referrer_bonus=int(referrer_bonus * 100),  # Convert to paise
        referee_bonus=int(referee_bonus * 100),
        min_booking_amount=int(min_booking_amount * 100),
        max_referrals_per_user=max_referrals_per_user,
        is_active=is_active,
        valid_until=valid_until
    )
    
    db.session.add(config)
    db.session.commit()
    
    return config


def referral_stats():
    """Enhanced referral statistics"""
    config = ReferralConfig.query.filter_by(is_active=True).first()
    
    referral_transactions = WalletTransaction.query.filter(
        WalletTransaction.reason == "referral_bonus"
    )
    
    total_payout = referral_transactions.with_entities(
        func.sum(WalletTransaction.amount)
    ).scalar() or 0
    
    total_referrals = referral_transactions.count()
    
    # Top referrers
    top_referrers = db.session.query(
        Student.id,
        Student.name,
        Student.phone,
        Student.referral_code,
        func.count(func.distinct(
            case(
                (Student.referred_by_code == Student.referral_code, Student.id),
                else_=None
            )
        )).label("referral_count")
    ).group_by(Student.id).order_by(desc("referral_count")).limit(10).all()
    
    return {
        "active_config": config.id if config else None,
        "total_referral_payout": total_payout / 100,
        "total_referrals": total_referrals,
        "average_payout": round((total_payout / total_referrals / 100), 2) if total_referrals > 0 else 0,
        "top_referrers": [
            {
                "student_id": r.id,
                "name": r.name,
                "phone": r.phone,
                "referral_code": r.referral_code,
                "referral_count": r.referral_count
            }
            for r in top_referrers
        ]
    }


def wallet_summary():
    """Enhanced wallet summary"""
    total_balance = db.session.query(func.sum(Wallet.balance)).scalar() or 0
    total_earned = db.session.query(func.sum(Wallet.total_earned)).scalar() or 0
    total_spent = db.session.query(func.sum(Wallet.total_spent)).scalar() or 0
    
    # Wallets with balance
    wallets_with_balance = Wallet.query.filter(Wallet.balance > 0).count()
    
    # Recent transactions
    recent_transactions = WalletTransaction.query.order_by(
        desc(WalletTransaction.created_at)
    ).limit(10).all()
    
    return {
        "total_wallet_balance": total_balance / 100,
        "total_earned": total_earned / 100,
        "total_spent": total_spent / 100,
        "wallets_with_balance": wallets_with_balance,
        "recent_transactions": [
            {
                "id": t.id,
                "amount": t.amount / 100,
                "type": t.transaction_type,
                "reason": t.reason,
                "created_at": t.created_at.isoformat()
            }
            for t in recent_transactions
        ]
    }


# ============================================================================
# HOSTEL & BOOKING MANAGEMENT
# ============================================================================

def bookings_monthly_trend():
    """Monthly booking trends"""
    return db.session.query(
        func.strftime('%Y-%m', Booking.booking_date).label("month"),
        func.count(Booking.id).label("count"),
        func.sum(Booking.booking_amount).label("revenue")
    ).group_by("month").order_by("month").all()


def bookings_by_city():
    """Bookings breakdown by city"""
    return db.session.query(
        Hostel.city,
        func.count(Booking.id).label("booking_count"),
        func.sum(Booking.booking_amount).label("total_revenue")
    ).join(Booking).group_by(Hostel.city).order_by(desc("booking_count")).all()


def admin_list_hostels(page=1, per_page=20, active_only=False, city=None, 
                       sort_by="registered_at", order="desc"):
    """Enhanced hostel listing with filters and sorting"""
    query = Hostel.query
    
    if active_only:
        query = query.filter_by(is_active=True)
    
    if city:
        query = query.filter_by(city=city)
    
    # Sorting
    sort_column = getattr(Hostel, sort_by, Hostel.registered_at)
    if order == "desc":
        query = query.order_by(desc(sort_column))
    else:
        query = query.order_by(sort_column)
    
    return query.paginate(page=page, per_page=per_page, error_out=False)


def toggle_featured_hostel(hostel_id, value: bool):
    """Toggle featured status"""
    hostel = Hostel.query.get_or_404(hostel_id)
    hostel.is_featured = value
    db.session.commit()
    return hostel


def toggle_verified_hostel(hostel_id, value: bool):
    """Toggle verified status"""
    hostel = Hostel.query.get_or_404(hostel_id)
    hostel.is_verified = value
    db.session.commit()
    return hostel


def deactivate_hostel(hostel_id):
    """Deactivate hostel"""
    hostel = Hostel.query.get_or_404(hostel_id)
    hostel.is_active = False
    db.session.commit()
    return hostel


def admin_list_bookings(status=None, city=None, page=1, per_page=20):
    """Enhanced booking list with pagination"""
    query = Booking.query.join(Hostel)
    
    if status:
        query = query.filter(Booking.booking_status == status)
    if city:
        query = query.filter(Hostel.city == city)
    
    return query.order_by(desc(Booking.booking_date)).paginate(
        page=page, per_page=per_page, error_out=False
    )


def approve_booking(booking_id):
    """Approve pending booking"""
    booking = Booking.query.get_or_404(booking_id)
    booking.booking_status = "confirmed"
    
    if booking.hostel.vacancy > 0:
        booking.hostel.vacancy -= 1
    
    db.session.commit()
    return booking


def cancel_booking(booking_id, reason):
    """Cancel booking with reason"""
    booking = Booking.query.get_or_404(booking_id)
    old_status = booking.booking_status
    
    booking.booking_status = "cancelled"
    booking.cancellation_reason = reason
    booking.cancelled_at = datetime.utcnow()
    
    # Restore vacancy if it was confirmed
    if old_status == "confirmed":
        booking.hostel.vacancy += 1
    
    db.session.commit()
    return booking


# ============================================================================
# REVIEW MANAGEMENT
# ============================================================================

def pending_reviews(page=1, per_page=20):
    """Get pending reviews with pagination"""
    return Review.query.filter_by(is_approved=False).order_by(
        desc(Review.created_at)
    ).paginate(page=page, per_page=per_page, error_out=False)


def approve_review(review_id):
    """Approve review and update hostel rating"""
    review = Review.query.get_or_404(review_id)
    hostel = review.hostel
    
    review.is_approved = True
    
    hostel.rating_count += 1
    hostel.rating_avg = (
        ((hostel.rating_avg * (hostel.rating_count - 1)) + review.rating)
        / hostel.rating_count
    )
    
    db.session.commit()
    return review


def reject_review(review_id, reason=None):
    """Reject/Delete review"""
    review = Review.query.get_or_404(review_id)
    db.session.delete(review)
    db.session.commit()


# ============================================================================
# CITY & LOCALITY MANAGEMENT
# ============================================================================

def city_dashboard():
    """City-wise hostel distribution"""
    return [
        {
            "city": city.name,
            "id":city.id,
            "state": city.state,
            "localities": city.localities.count(),
            "hostels": city.hostels.filter_by(is_active=True).count(),
            "bookings": db.session.query(func.count(Booking.id)).join(Hostel).filter(
                Hostel.city_id == city.id
            ).scalar()
        }
        for city in City.query.filter_by(is_active=True).all()
    ]


def add_city(name, state):
    """Add new city"""
    city = City(name=name, state=state)
    db.session.add(city)
    db.session.commit()
    return city


def add_locality(city_id, name, pincode=None, popular_coachings=None):
    """Add new locality"""
    locality = Locality(
        city_id=city_id,
        name=name,
        pincode=pincode,
        popular_coachings=popular_coachings or []
    )
    db.session.add(locality)
    db.session.commit()
    return locality


# ============================================================================
# SEARCH & EXPORT FUNCTIONS
# ============================================================================

def admin_global_search(query):
    """Enhanced global search"""
    return {
        "students": Student.query.filter(
            or_(
                Student.phone.like(f"%{query}%"),
                Student.name.ilike(f"%{query}%"),
                Student.email.ilike(f"%{query}%")
            )
        ).limit(10).all(),
        
        "hostels": Hostel.query.filter(
            or_(
                Hostel.name.ilike(f"%{query}%"),
                Hostel.city.ilike(f"%{query}%"),
                Hostel.locality.ilike(f"%{query}%")
            )
        ).limit(10).all(),
        
        "bookings": Booking.query.filter(
            Booking.booking_uuid.like(f"%{query}%")
        ).limit(10).all(),
    }


def export_bookings_csv(start_date, end_date):
    """Export bookings to CSV with proper formatting"""
    bookings = Booking.query.join(Student).join(Hostel).filter(
        Booking.booking_date.between(start_date, end_date)
    ).all()
    
    output = StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow([
        'Booking ID', 'Booking UUID', 'Date', 'Status',
        'Student Name', 'Student Phone',
        'Hostel Name', 'City', 'Locality',
        'Booking Amount (₹)', 'Advance Paid (₹)', 'Remaining (₹)',
        'Check-in Date', 'Check-out Date'
    ])
    
    # Data rows
    for booking in bookings:
        writer.writerow([
            booking.id,
            booking.booking_uuid,
            booking.booking_date.strftime('%Y-%m-%d %H:%M:%S'),
            booking.booking_status,
            booking.student.name,
            booking.student.phone,
            booking.hostel.name,
            booking.hostel.city,
            booking.hostel.locality,
            booking.booking_amount / 100,  # Convert to rupees
            booking.advance_paid / 100,
            booking.remaining_amount / 100,
            booking.check_in_date.strftime('%Y-%m-%d') if booking.check_in_date else '',
            booking.check_out_date.strftime('%Y-%m-%d') if booking.check_out_date else ''
        ])
    
    return output.getvalue()


def export_hostels_csv():
    """Export all hostels to CSV"""
    hostels = Hostel.query.all()
    
    output = StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        'ID', 'Name', 'Type', 'City', 'Locality', 'Pincode',
        'Rent (₹)', 'Deposit (₹)', 'Total Capacity', 'Vacancy',
        'Rating Avg', 'Rating Count', 'Featured', 'Verified', 'Active',
        'Registered Date'
    ])
    
    for hostel in hostels:
        writer.writerow([
            hostel.id,
            hostel.name,
            hostel.hostel_type,
            hostel.city,
            hostel.locality,
            hostel.pincode,
            hostel.rent_amount / 100,
            hostel.security_deposit / 100,
            hostel.total_capacity,
            hostel.vacancy,
            round(hostel.rating_avg, 2),
            hostel.rating_count,
            'Yes' if hostel.is_featured else 'No',
            'Yes' if hostel.is_verified else 'No',
            'Yes' if hostel.is_active else 'No',
            hostel.registered_at.strftime('%Y-%m-%d')
        ])
    
    return output.getvalue()


def export_students_csv():
    """Export all students to CSV"""
    students = Student.query.all()
    
    output = StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        'ID', 'Name', 'Phone', 'Email', 'City', 'Locality',
        'Coaching Institute', 'Referral Code', 'Referred By',
        'Account Created', 'Last Login', 'Active', 'Verified'
    ])
    
    for student in students:
        writer.writerow([
            student.id,
            student.name,
            student.phone,
            student.email or '',
            student.city or '',
            student.locality or '',
            student.coaching_institute or '',
            student.referral_code,
            student.referred_by_code or '',
            student.account_created_at.strftime('%Y-%m-%d %H:%M:%S'),
            student.last_login_at.strftime('%Y-%m-%d %H:%M:%S') if student.last_login_at else 'Never',
            'Yes' if student.is_active else 'No',
            'Yes' if student.is_verified else 'No'
        ])
    
    return output.getvalue()
def export_reviews_csv():
    """Export all reviews to CSV"""
    reviews = Review.query.all()
    
    output = StringIO()
    writer = csv.writer(output)
    
    writer.writerow([
        'ID', 'Student Name', 'Student Phone', 'Hostel Name', 'City',
        'Rating', 'Cleanliness', 'Food', 'Staff', 'Location',
        'Review Text', 'Approved', 'Featured', 'Created Date'
    ])
    
    for review in reviews:
        writer.writerow([
            review.id,
            review.student.name if review.student else 'Anonymous',
            review.student.phone if review.student else '',
            review.hostel.name if review.hostel else 'N/A',
            review.hostel.city if review.hostel else '',
            review.rating,
            review.cleanliness_rating or '',
            review.food_rating or '',
            review.staff_rating or '',
            review.location_rating or '',
            review.review_text or '',
            'Yes' if review.is_approved else 'No',
            'Yes' if review.is_featured else 'No',
            review.created_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    return output.getvalue()


def admin_list_students(page=1, per_page=20, city=None, is_verified=None, 
                        is_active=True, search_query=None, sort_by="account_created_at", order="desc"):
    """Enhanced student listing with filters and sorting"""
    query = Student.query
    
    if city:
        query = query.filter_by(city=city)
    
    if is_verified is not None:
        is_verified_bool = is_verified == 'true'
        query = query.filter_by(is_verified=is_verified_bool)
    
    if is_active is not None:
        query = query.filter_by(is_active=is_active)
    
    if search_query:
        query = query.filter(
            or_(
                Student.name.ilike(f"%{search_query}%"),
                Student.phone.like(f"%{search_query}%"),
                Student.email.ilike(f"%{search_query}%")
            )
        )
    
    # Sorting
    sort_column = getattr(Student, sort_by, Student.account_created_at)
    if order == "desc":
        query = query.order_by(desc(sort_column))
    else:
        query = query.order_by(sort_column)
    
    return query.paginate(page=page, per_page=per_page, error_out=False)


def get_student_by_id(student_id):
    """Get student by ID"""
    return Student.query.get(student_id)

def get_hostel_by_id(hostel_id):
    """Get hostel by ID"""
    return Hostel.query.get(hostel_id)

def get_hostel_details_by_id(hostel_id):
    """Get hostel by ID"""
    hostel = Hostel.query.get(hostel_id)
    owner = HostelOwnerMap.query.filter_by(hostel_id=hostel_id, is_primary=True).first()
    photos = HostelPhoto.query.filter_by(hostel_id=hostel_id).all()
    facilities = HostelFacility.query.filter_by(hostel_id=hostel_id).all()
    rules = HostelRule.query.filter_by(hostel_id=hostel_id).all()
    location = HostelLocationMap.query.filter_by(hostel_id=hostel_id).first()
    print(hostel, owner, photos, facilities, rules, location)
    return {
        "hostel": hostel.to_dict() if hostel else None,
        "primary_owner": owner.to_dict() if owner else None,
        "photos": [{"id":x.id,"photo_url":x.photo_url} for x in photos],
        "facilities": [x.to_dict() for x in facilities],
        "rules": [x.to_dict() for x in rules],
        "location": location.to_dict() if location else None
    }


def get_booking_by_id(booking_id):
    """Get booking by ID"""
    return Booking.query.get(booking_id)


def get_review_by_id(review_id):
    """Get review by ID"""
    return Review.query.get(review_id)


def get_hostel_revenue(hostel_id):
    """Get total revenue for a hostel"""
    revenue = db.session.query(func.sum(Booking.booking_amount)).filter(
        and_(
            Booking.hostel_id == hostel_id,
            Booking.booking_status.in_(["confirmed", "completed"])
        )
    ).scalar() or 0
    
    return revenue / 100  # Convert to rupees


def all_reviews(page=1, per_page=20, hostel_id=None, rating=None):
    """Get all reviews with optional filters"""
    query = Review.query
    
    if hostel_id:
        query = query.filter_by(hostel_id=hostel_id)
    
    if rating:
        query = query.filter_by(rating=rating)
    
    return query.order_by(desc(Review.created_at)).paginate(
        page=page, per_page=per_page, error_out=False
    )


def approved_reviews(page=1, per_page=20, hostel_id=None, min_rating=1):
    """Get approved reviews with optional filters"""
    query = Review.query.filter_by(is_approved=True)
    
    if hostel_id:
        query = query.filter_by(hostel_id=hostel_id)
    
    if min_rating:
        query = query.filter(Review.rating >= min_rating)
    
    return query.order_by(desc(Review.created_at)).paginate(
        page=page, per_page=per_page, error_out=False
    )


def toggle_featured_review(review_id, is_featured):
    """Toggle featured status for review"""
    review = Review.query.get_or_404(review_id)
    review.is_featured = is_featured
    db.session.commit()
    return review


def verify_student(student_id):
    """Manually verify student"""
    student = Student.query.get_or_404(student_id)
    student.is_verified = True
    db.session.commit()
    return student


def deactivate_student(student_id, reason=''):
    """Deactivate student account"""
    student = Student.query.get_or_404(student_id)
    student.is_active = False
    db.session.commit()
    return student


def reactivate_student(student_id):
    """Reactivate student account"""
    student = Student.query.get_or_404(student_id)
    student.is_active = True
    db.session.commit()
    return student


def get_student_referral_stats(student_id):
    """Get referral statistics for a specific student"""
    student = Student.query.get_or_404(student_id)
    
    # Count students referred by this student
    referrals_count = Student.query.filter_by(referred_by_code=student.referral_code).count()
    
    # Get referral wallet transactions for this student
    referral_earnings = db.session.query(func.sum(WalletTransaction.amount)).filter(
        and_(
            WalletTransaction.wallet_id == student.wallet.id if student.wallet else None,
            WalletTransaction.reason == "referral_bonus"
        )
    ).scalar() or 0
    
    return {
        "referral_code": student.referral_code,
        "total_referrals": referrals_count,
        "referral_earnings": referral_earnings / 100  # Convert to rupees
    }

def create_hostel(name, hostel_type, city_id, locality_id, hostel_address,
                  rent_amount, security_deposit=0, rent_type='monthly',
                  total_capacity=0, description=None, short_description=None,
                  owner_ids=None, facilities=None, rules=None, 
                  is_featured=False, is_verified=False):
    """Create a new hostel with owners, facilities, and rules in separate tables"""
    
    hostel = Hostel(
        name=name,
        hostel_type=hostel_type,
        city_id=city_id,
        locality_id=locality_id,
        city=get_city_by_id(city_id).name,
        locality=get_locality_by_id(locality_id).name,
        hostel_address=hostel_address,
        rent_amount=int(rent_amount * 100),  # Convert to paise
        security_deposit=int(security_deposit * 100),
        rent_type=rent_type,
        total_capacity=total_capacity,
        vacancy=total_capacity,
        description=description,
        short_description=short_description,
        is_featured=is_featured,
        is_verified=is_verified,
        is_active=True,
        registered_at=datetime.utcnow(),
        last_updated_at=datetime.utcnow()
    )
    
    db.session.add(hostel)
    db.session.flush()  # Flush to get the hostel ID without committing
    
    # Add owners via HostelOwnerMap
    if owner_ids:
        for owner_id in owner_ids:
            owner_map = HostelOwnerMap(
                hostel_id=hostel.id,
                owner_id=owner_id,
                is_primary=owner_id == owner_ids[0]  # First owner is primary
            )
            db.session.add(owner_map)
    
    # Add facilities via HostelFacility
    if facilities:
        for facility_data in facilities:
            facility_link = HostelFacility(
                hostel_id=hostel.id,
                facility_id=facility_data,
                is_available=True,
                notes=""
            )
            db.session.add(facility_link)
    
    # Add rules via HostelRule
    if rules:
        for idx, rule_data in enumerate(rules):
            rule = HostelRule(
                hostel_id=hostel.id,
                rule_text=rule_data.get('title') if isinstance(rule_data, dict) else rule_data,
                rule_type=rule_data.get('description') if isinstance(rule_data, dict) else None,
                display_order=idx
            )
            db.session.add(rule)
    
    db.session.commit()
    return hostel


def update_hostel(hostel_id, name, hostel_type, city_id, locality_id, hostel_address,
                  rent_amount, security_deposit=0, rent_type='monthly',
                  total_capacity=0, description=None, short_description=None,
                  owner_ids=None, facilities=None, rules=None, 
                  is_featured=False, is_verified=False):
    """Update an existing hostel and its related data in separate tables"""
    
    hostel = Hostel.query.get_or_404(hostel_id)
    
    # Update basic hostel info
    hostel.name = name
    hostel.hostel_type = hostel_type
    hostel.city_id = city_id
    hostel.locality_id = locality_id
    hostel.hostel_address = hostel_address
    hostel.city = get_city_by_id(city_id).name
    hostel.locality = get_locality_by_id(locality_id).name
    hostel.rent_amount = int(rent_amount * 100)
    hostel.security_deposit = int(security_deposit * 100)
    hostel.rent_type = rent_type
    hostel.description = description
    hostel.short_description = short_description
    hostel.is_featured = is_featured
    hostel.is_verified = is_verified
    hostel.last_updated_at = datetime.utcnow()
    
    # Update capacity and vacancy
    old_capacity = hostel.total_capacity
    hostel.total_capacity = total_capacity
    # Adjust vacancy based on capacity change
    if old_capacity > 0:
        booked_units = old_capacity - hostel.vacancy
        hostel.vacancy = max(0, total_capacity - booked_units)
    else:
        hostel.vacancy = total_capacity
    
    # Update owners - delete existing and add new
    if owner_ids is not None:
        HostelOwnerMap.query.filter_by(hostel_id=hostel_id).delete()
        for owner_id in owner_ids:
            owner_map = HostelOwnerMap(
                hostel_id=hostel_id,
                owner_id=owner_id,
                is_primary=owner_id == owner_ids[0]  # First owner is primary
            )
            db.session.add(owner_map)
    
    # Update facilities - delete existing and add new
    if facilities is not None:
        HostelFacility.query.filter_by(hostel_id=hostel_id).delete()
        for facility_data in facilities:
            facility_link = HostelFacility(
                hostel_id=hostel_id,
                facility_id=facility_data,
                is_available=True,
                notes=""
            )
            db.session.add(facility_link)
    
    # Update rules - delete existing and add new
    if rules is not None:
        HostelRule.query.filter_by(hostel_id=hostel_id).delete()
        for idx, rule_data in enumerate(rules):
            rule = HostelRule(
                hostel_id=hostel_id,
                rule_text=rule_data.get('title') if isinstance(rule_data, dict) else rule_data,
                rule_type=rule_data.get('description') if isinstance(rule_data, dict) else None,
                display_order=idx
            )
            db.session.add(rule)
    
    db.session.commit()
    return hostel

def get_hostel_rules(hostel_id):
    """Get all rules for a hostel"""
    return HostelRule.query.filter_by(hostel_id=hostel_id).order_by(HostelRule.display_order).all()

def get_hostel_location(hostel_id):
    """Get latitude & Longitude location for a hostel"""
    return HostelLocationMap.query.filter_by(hostel_id=hostel_id).all()

def update_hostel_location(hostel_id, latitude, longitude):
    """Update or add location for a hostel"""
    location = HostelLocationMap.query.filter_by(hostel_id=hostel_id).first()
    if location:
        location.latitude = latitude
        location.longitude = longitude
    else:
        location = HostelLocationMap(
            hostel_id=hostel_id,
            latitude=latitude,
            longitude=longitude
        )
        db.session.add(location)
    db.session.commit()
    return location

def delete_hostel_location(hostel_id):
    """Delete location for a hostel"""
    HostelLocationMap.query.filter_by(hostel_id=hostel_id).delete()
    db.session.commit()

def set_hostel_location(hostel_id, latitude, longitude):
    """Add location for a hostel"""
    location = HostelLocationMap(
        hostel_id=hostel_id,
        latitude=latitude,
        longitude=longitude
    )
    db.session.add(location)
    db.session.commit()
    return location

def get_hostel_photos(hostel_id):
    """Get all photos for a hostel"""
    return HostelPhoto.query.filter_by(hostel_id=hostel_id).all()

def add_hostel_photo(hostel_id, display_order, photo_type, photo_url):
    """Add a photo to a hostel"""
    
    photo = HostelPhoto(
        hostel_id=hostel_id,
        photo_type=photo_type,
        photo_url=photo_url,
        display_order=display_order
    )
    db.session.add(photo)
    db.session.commit()
    return photo

def delete_hostel_photos(hostel_id, photo_ids):
    """Delete photos from a hostel"""
    HostelPhoto.query.filter(
        and_(
            HostelPhoto.hostel_id == hostel_id,
            HostelPhoto.id.in_(photo_ids)
        )
    ).delete(synchronize_session=False)
    db.session.commit()

def get_all_hostel_owners():
    return HostelOwner.query.all()

def get_all_facilities():
    return Facility.query.all()

def get_localities_by_city(city_id):
    return Locality.query.filter_by(city_id=city_id).all()

def get_city_by_id(city_id):
    return City.query.get(city_id)

def get_locality_by_id(locality_id):
    return Locality.query.get(locality_id)

def add_hostel_owner(name, email, phone, address, bank, ifsc):
    """Add new hostel owner"""
    owner = HostelOwner(
        owner_name=name,
        owner_email=email,
        owner_phone=phone,
        owner_address=address,
        bank_account=bank,
        bank_ifsc=ifsc,
        created_at=datetime.utcnow(),
        is_active=True
    )
    db.session.add(owner)
    db.session.commit()
    return owner