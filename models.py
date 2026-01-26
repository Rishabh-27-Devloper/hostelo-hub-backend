from sqlalchemy import Index, CheckConstraint
from datetime import datetime
from decimal import Decimal
import uuid
import random
import string
from extentions import db

def generate_uuid():
    """Generate unique UUID for records"""
    return str(uuid.uuid4())

def generate_referral_code():
    """Generate unique 8-character referral code"""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

def generate_otp():
    """Generate 6-digit OTP"""
    return ''.join(random.choices(string.digits, k=6))

# ============================================================================
# STUDENT & AUTHENTICATION MODELS
# ============================================================================

class Student(db.Model):
    """Student/User model with OTP-based authentication"""
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, default=generate_uuid, nullable=False)
    
    # Basic Info
    name = db.Column(db.String(100))
    email = db.Column(db.String(120), unique=True, index=True)  # Optional
    phone = db.Column(db.String(15), unique=True, nullable=False, index=True)  # Primary login
    
    # Location Info
    city = db.Column(db.String(50), index=True)  # Indexed for search
    locality = db.Column(db.String(100), index=True)  # Area/locality for better search
    pincode = db.Column(db.String(10), index=True)  # String to handle leading zeros
    coaching_institute = db.Column(db.String(100), index=True)  # For locality-based search
    
    # Referral System
    referral_code = db.Column(db.String(20), unique=True, default=generate_referral_code, index=True)
    referred_by_code = db.Column(db.String(20), index=True)  # Track who referred this student
    
    # Timestamps
    account_created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login_at = db.Column(db.DateTime)
    
    # Status
    is_active = db.Column(db.Boolean, default=True, index=True)
    is_verified = db.Column(db.Boolean, default=False)  # Phone verification status
    
    # Relationships
    saved_locations = db.relationship("SavedLocation", back_populates="student", lazy='dynamic', cascade="all, delete-orphan")
    bookings = db.relationship("Booking", back_populates="student", lazy='dynamic', cascade="all, delete-orphan")
    wallet = db.relationship("Wallet", back_populates="student", uselist=False, cascade="all, delete-orphan")
    wishlist = db.relationship("Wishlist", back_populates="student", lazy='dynamic', cascade="all, delete-orphan")
    reviews = db.relationship("Review", back_populates="student", lazy='dynamic', cascade="all, delete-orphan")
    notifications = db.relationship("Notification", back_populates="student", lazy='dynamic', cascade="all, delete-orphan")
    
    # Indexes for common queries
    __table_args__ = (
        Index('idx_student_city_locality', 'city', 'locality'),
        Index('idx_student_phone_active', 'phone', 'is_active'),
    )
    
    def __repr__(self):
        return f'<Student {self.name} - {self.phone}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'uuid': self.uuid,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'city': self.city,
            'locality': self.locality,
            'coaching_institute': self.coaching_institute,
            'referral_code': self.referral_code,
            'account_created_at': self.account_created_at.isoformat() if self.account_created_at else None,
            'is_verified': self.is_verified,
            'is_active': self.is_active,
            'pincode': self.pincode,
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at else None
        }

class OTP(db.Model):
    """Store OTPs for phone verification and login"""
    __tablename__ = "otps"
    
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(15), nullable=False, index=True)
    otp_code = db.Column(db.String(6), nullable=False)
    
    purpose = db.Column(db.String(20), nullable=False)  # 'login', 'registration', 'verification'
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)  # OTP valid for 10 minutes
    
    is_used = db.Column(db.Boolean, default=False)
    used_at = db.Column(db.DateTime)
    
    attempts = db.Column(db.Integer, default=0)  # Track verification attempts
    
    __table_args__ = (
        Index('idx_otp_phone_purpose', 'phone', 'purpose', 'is_used'),
    )
    
    def __repr__(self):
        return f'<OTP {self.phone} - {self.purpose}>'

class SavedLocation(db.Model):
    """Student's saved locations for quick search"""
    __tablename__ = "saved_locations"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    
    location_name = db.Column(db.String(100))  # Custom name like "My Coaching Area"
    city = db.Column(db.String(50))
    locality = db.Column(db.String(100))
    pincode = db.Column(db.String(10))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    student = db.relationship("Student", back_populates="saved_locations")
    
    def __repr__(self):
        return f'<SavedLocation {self.location_name} - {self.city}>'

# ============================================================================
# LOCALITY & CITY MODELS (NEW - For better organization)
# ============================================================================

class City(db.Model):
    """Master list of cities"""
    __tablename__ = "cities"
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False, index=True)
    state = db.Column(db.String(50))
    
    is_active = db.Column(db.Boolean, default=True)
    display_order = db.Column(db.Integer, default=0)  # For sorting in UI
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    localities = db.relationship("Locality", back_populates="city_ref", lazy='dynamic', cascade="all, delete-orphan")
    hostels = db.relationship("Hostel", back_populates="city_ref", lazy='dynamic')
    
    def __repr__(self):
        return f'<City {self.name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'state': self.state,
            'locality_count': self.localities.count(),
            'hostel_count': self.hostels.filter_by(is_active=True).count()
        }
    
    def to_list(self):
        """For dropdowns and simple lists"""
        return [self.name]

class Locality(db.Model):
    """Localities/Areas within cities"""
    __tablename__ = "localities"
    
    id = db.Column(db.Integer, primary_key=True)
    city_id = db.Column(db.Integer, db.ForeignKey("cities.id", ondelete="CASCADE"), nullable=False)
    
    name = db.Column(db.String(100), nullable=False, index=True)
    pincode = db.Column(db.String(10))
    
    # Popular coaching institutes in this locality (JSON array)
    popular_coachings = db.Column(db.JSON, default=list)  # ['Allen', 'Resonance']
    
    # Coordinates for map (optional)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    
    is_active = db.Column(db.Boolean, default=True)
    display_order = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    city_ref = db.relationship("City", back_populates="localities")
    hostels = db.relationship("Hostel", back_populates="locality_ref", lazy='dynamic')
    
    __table_args__ = (
        Index('idx_locality_city_name', 'city_id', 'name'),
    )
    
    def __repr__(self):
        return f'<Locality {self.name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'city': self.city_ref.name if self.city_ref else None,
            'pincode': self.pincode,
            'popular_coachings': self.popular_coachings,
            'hostel_count': self.hostels.filter_by(is_active=True).count()
        }

# ============================================================================
# HOSTEL MODELS
# ============================================================================

class Hostel(db.Model):
    """Main hostel model"""
    __tablename__ = "hostels"

    id = db.Column(db.Integer, primary_key=True)
    hostel_uuid = db.Column(db.String(36), unique=True, default=generate_uuid, nullable=False)

    # Basic Info
    name = db.Column(db.String(100), nullable=False, index=True)
    hostel_type = db.Column(db.String(20), nullable=False)  # 'boys', 'girls', 'unisex'
    hostel_address = db.Column(db.Text)
    
    # Location - Link to City and Locality tables
    city_id = db.Column(db.Integer, db.ForeignKey("cities.id"), nullable=False, index=True)
    locality_id = db.Column(db.Integer, db.ForeignKey("localities.id"), index=True)
    pincode = db.Column(db.String(10), index=True)
    
    # Legacy fields for backward compatibility
    city = db.Column(db.String(50), index=True)  # Denormalized for faster queries
    locality = db.Column(db.String(100), index=True)  # Denormalized
    
    # Pricing - Use INTEGER for paise/cents to avoid float precision issues
    rent_amount = db.Column(db.Integer, nullable=False)  # Store in paise (₹5000 = 500000 paise)
    security_deposit = db.Column(db.Integer, default=0)  # Security deposit in paise
    rent_type = db.Column(db.String(20), default='monthly')  # 'monthly', 'annual'
    
    # Availability
    total_capacity = db.Column(db.Integer, default=0)
    vacancy = db.Column(db.Integer, default=0)
    
    # Ratings
    rating_avg = db.Column(db.Float, default=0)
    rating_count = db.Column(db.Integer, default=0)
    
    # Admin fields
    is_featured = db.Column(db.Boolean, default=False, index=True)  # Show on homepage
    is_verified = db.Column(db.Boolean, default=False)  # Admin verified
    is_active = db.Column(db.Boolean, default=True, index=True)
    
    # SEO & Marketing
    description = db.Column(db.Text)  # Detailed description
    short_description = db.Column(db.String(200))  # For cards/previews
    
    # Timestamps
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_viewed_at = db.Column(db.DateTime)
    
    # Relationships
    city_ref = db.relationship("City", back_populates="hostels")
    locality_ref = db.relationship("Locality", back_populates="hostels")
    
    owners = db.relationship("HostelOwnerMap", back_populates="hostel", lazy='dynamic', cascade="all, delete-orphan")
    facilities = db.relationship("HostelFacility", back_populates="hostel", lazy='dynamic', cascade="all, delete-orphan")
    rules = db.relationship("HostelRule", back_populates="hostel", lazy='dynamic', cascade="all, delete-orphan")
    photos = db.relationship("HostelPhoto", back_populates="hostel", lazy='dynamic', cascade="all, delete-orphan")
    bookings = db.relationship("Booking", back_populates="hostel", lazy='dynamic')
    reviews = db.relationship("Review", back_populates="hostel", lazy='dynamic', cascade="all, delete-orphan")
    wishlist_entries = db.relationship("Wishlist", back_populates="hostel", lazy='dynamic', cascade="all, delete-orphan")
    location_map = db.relationship("HostelLocationMap", back_populates="hostel", uselist=False, cascade="all, delete-orphan")
    
    # Indexes for search optimization
    __table_args__ = (
        Index('idx_hostel_city_locality', 'city_id', 'locality_id', 'is_active'),
        Index('idx_hostel_type_active', 'hostel_type', 'is_active'),
        Index('idx_hostel_featured', 'is_featured', 'is_active'),
        Index('idx_hostel_rating', 'rating_avg', 'is_active'),
        CheckConstraint('vacancy >= 0', name='check_vacancy_positive'),
        CheckConstraint('vacancy <= total_capacity', name='check_vacancy_capacity'),
    )
    
    def __repr__(self):
        return f'<Hostel {self.name} - {self.city}>'
    
    def to_dict(self, include_details=False):
        """Convert to dictionary for API responses"""
        base_dict = {
            'id': self.id,
            'uuid': self.hostel_uuid,
            'name': self.name,
            'hostel_type': self.hostel_type,
            'city': self.city,
            'city_id':self.city_id,
            'locality_id':self.locality_id,
            "hostel_address":self.hostel_address, 
            "rent_type":self.rent_type,
            'locality': self.locality,
            'rent_amount': self.rent_amount,
            'security_deposit': self.security_deposit,
            'vacancy': self.vacancy,
            'total_capacity': self.total_capacity,
            'rating_avg': round(self.rating_avg, 1),
            'rating_count': self.rating_count,
            'is_active':self.is_active,
            'is_verified':self.is_verified,
            'is_featured': self.is_featured,
            'short_description': self.short_description,
            'description': self.description,
            'photos': [p.photo_url for p in self.photos.all()],
            'location': {
                'latitude': self.location_map.latitude if self.location_map else None,
                'longitude': self.location_map.longitude if self.location_map else None
            }

        }
        
        if include_details:
            base_dict.update({
                'address': self.hostel_address,
                'description': self.description,
                'facilities': [f.facility.to_dict() for f in self.facilities.all()],
                'photos': [p.photo_url for p in self.photos.all()],
                'rules': [r.rule_text for r in self.rules.all()],
            })
        
        return base_dict

class HostelFacility(db.Model):
    """Link hostels to facilities"""
    __tablename__ = "hostel_facilities"

    id = db.Column(db.Integer, primary_key=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id", ondelete="CASCADE"), nullable=False)
    facility_id = db.Column(db.Integer, db.ForeignKey("facilities.id", ondelete="CASCADE"), nullable=False)
    
    # Additional details
    is_available = db.Column(db.Boolean, default=True)  # Some facilities might be temporarily unavailable
    notes = db.Column(db.String(200))  # e.g., "WiFi speed: 50 Mbps"
    
    # Relationships
    hostel = db.relationship("Hostel", back_populates="facilities")
    facility = db.relationship("Facility", back_populates="hostel_facilities")
    
    __table_args__ = (
        Index('idx_hostel_facility', 'hostel_id', 'facility_id', unique=True),
    )
    def to_dict(self):
        return {
            'facility': self.facility.to_dict(),
            'is_available': self.is_available,
            'notes': self.notes
        }
    def to_dict_list(self):
        """For simple lists"""
        return self.facility.to_dict()

class HostelRule(db.Model):
    """Hostel rules and regulations"""
    __tablename__ = "hostel_rules"

    id = db.Column(db.Integer, primary_key=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id", ondelete="CASCADE"), nullable=False)
    
    rule_text = db.Column(db.Text, nullable=False)
    rule_type = db.Column(db.String(30))  # 'timing', 'visitors', 'general'
    display_order = db.Column(db.Integer, default=0)
    
    # Relationships
    hostel = db.relationship("Hostel", back_populates="rules")
    
    def __repr__(self):
        return f'<HostelRule {self.hostel_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'rule_text': self.rule_text,
            'rule_type': self.rule_type,
            'title': self.rule_text,
            'discription': self.rule_type
        }
    def to_dict_list(self):
        """For simple lists"""
        return [self.rule_text]

class HostelOwnerMap(db.Model):
    """Map hostels to owners (many-to-many relationship)"""
    __tablename__ = "hostel_owner_map"

    id = db.Column(db.Integer, primary_key=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id", ondelete="CASCADE"), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey("hostel_owners.id", ondelete="CASCADE"), nullable=False)
    
    ownership_percentage = db.Column(db.Integer, default=100)  # For multiple owners
    is_primary = db.Column(db.Boolean, default=True)  # Primary contact
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    hostel = db.relationship("Hostel", back_populates="owners")
    owner = db.relationship("HostelOwner", back_populates="hostel_mappings")
    
    __table_args__ = (
        Index('idx_hostel_owner', 'hostel_id', 'owner_id', unique=True),
    )

    def to_dict(self):
        return {
            'hostel_id': self.hostel_id,
            'owner_id': self.owner_id,
            'ownership_percentage': self.ownership_percentage,
            'is_primary': self.is_primary
        }

class HostelPhoto(db.Model):
    """Hostel photos/images"""
    __tablename__ = "hostel_photos"

    id = db.Column(db.Integer, primary_key=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id", ondelete="CASCADE"), nullable=False)
    
    photo_url = db.Column(db.Text, nullable=False)
    photo_type = db.Column(db.String(20), default='general')  # 'cover', 'room', 'facility', 'general'
    caption = db.Column(db.String(200))
    display_order = db.Column(db.Integer, default=0)
    
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    hostel = db.relationship("Hostel", back_populates="photos")
    
    def __repr__(self):
        return f'<HostelPhoto {self.hostel_id}>'

class HostelLocationMap(db.Model):
    """Hostel location coordinates for map integration"""
    __tablename__ = "hostel_location_map"

    id = db.Column(db.Integer, primary_key=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id", ondelete="CASCADE"), nullable=False)
    
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    hostel = db.relationship("Hostel", back_populates="location_map", uselist=False)
    
    def __repr__(self):
        return f'<HostelLocationMap {self.hostel_id}>'
    
    def to_dict(self):
        return {
            'hostel_id': self.hostel_id,
            'latitude': self.latitude,
            'longitude': self.longitude
        }

class HostelOwner(db.Model):
    """Hostel owner information"""
    __tablename__ = "hostel_owners"

    id = db.Column(db.Integer, primary_key=True)
    
    owner_name = db.Column(db.String(100), nullable=False)
    owner_phone = db.Column(db.String(15), nullable=False, index=True)
    owner_email = db.Column(db.String(120))
    owner_address = db.Column(db.Text)
    
    # Bank details for future commission system
    bank_account = db.Column(db.String(50))
    bank_ifsc = db.Column(db.String(20))
    
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    hostel_mappings = db.relationship("HostelOwnerMap", back_populates="owner", lazy='dynamic')
    
    def __repr__(self):
        return f'<HostelOwner {self.owner_name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'owner_name': self.owner_name,
            'owner_phone': self.owner_phone,
            'owner_email': self.owner_email,
            'owner_address': self.owner_address
        }

class Facility(db.Model):
    """Master list of facilities"""
    __tablename__ = "facilities"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    icon = db.Column(db.String(50))  # Icon name/emoji for UI
    category = db.Column(db.String(30))  # 'basic', 'premium', 'security'
    
    display_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    hostel_facilities = db.relationship("HostelFacility", back_populates="facility", lazy='dynamic')
    
    def __repr__(self):
        return f'<Facility {self.name}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'icon': self.icon,
            'category': self.category
        }

# ============================================================================
# BOOKING & PAYMENT MODELS
# ============================================================================

class Booking(db.Model):
    """Student hostel bookings"""
    __tablename__ = "bookings"

    id = db.Column(db.Integer, primary_key=True)
    booking_uuid = db.Column(db.String(36), unique=True, default=generate_uuid, nullable=False, index=True)

    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id", ondelete="CASCADE"), nullable=False, index=True)

    # Booking details
    booking_status = db.Column(db.String(20), default="pending", index=True)  # 'pending', 'confirmed', 'cancelled', 'completed'
    booking_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    check_in_date = db.Column(db.Date)
    check_out_date = db.Column(db.Date)
    
    # Pricing - in paise
    booking_amount = db.Column(db.Integer, nullable=False)  # Amount student needs to pay
    advance_paid = db.Column(db.Integer, default=0)  # Advance payment
    remaining_amount = db.Column(db.Integer, default=0)
    
    # Payment tracking
    transaction_id = db.Column(db.Integer, db.ForeignKey("transactions.id"))
    
    # Admin notes
    admin_notes = db.Column(db.Text)
    cancellation_reason = db.Column(db.Text)
    cancelled_at = db.Column(db.DateTime)
    
    # Relationships
    student = db.relationship("Student", back_populates="bookings")
    hostel = db.relationship("Hostel", back_populates="bookings")
    transaction = db.relationship("Transaction", backref="booking", uselist=False)
    
    __table_args__ = (
        Index('idx_booking_student_status', 'student_id', 'booking_status'),
        Index('idx_booking_hostel_status', 'hostel_id', 'booking_status'),
    )
    
    def __repr__(self):
        return f'<Booking {self.booking_uuid} - {self.booking_status}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'uuid': self.booking_uuid,
            'student_id': self.student_id,
            'hostel': self.hostel.to_dict() if self.hostel else None,
            'booking_status': self.booking_status,
            'booking_date': self.booking_date.isoformat(),
            'booking_amount': self.booking_amount / 100,  # Convert to rupees
            'advance_paid': self.advance_paid / 100,
            'remaining_amount': self.remaining_amount / 100,
            'check_in_date': self.check_in_date.isoformat() if self.check_in_date else None,
            'check_out_date': self.check_out_date.isoformat() if self.check_out_date else None,
        }

class Transaction(db.Model):
    """Payment transactions"""
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    transaction_uuid = db.Column(db.String(36), unique=True, default=generate_uuid, nullable=False, index=True)

    # Payment gateway details
    payment_gateway = db.Column(db.String(20))  # 'razorpay', 'paytm', 'phonepe'
    payment_gateway_id = db.Column(db.String(100), index=True)  # Gateway transaction ID
    payment_method = db.Column(db.String(20))  # 'upi', 'card', 'netbanking', 'wallet'
    
    # Amount in paise
    amount = db.Column(db.Integer, nullable=False)
    currency = db.Column(db.String(3), default='INR')
    
    # Status tracking
    status = db.Column(db.String(20), default='pending', index=True)  # 'pending', 'success', 'failed', 'refunded'
    verification_status = db.Column(db.Boolean, default=False)
    
    # Metadata
    payment_details = db.Column(db.JSON)  # Store gateway response
    error_message = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    verified_at = db.Column(db.DateTime)
    
    def __repr__(self):
        return f'<Transaction {self.transaction_uuid} - {self.status}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'uuid': self.transaction_uuid,
            'payment_gateway': self.payment_gateway,
            'payment_method': self.payment_method,
            'amount': self.amount / 100,  # Convert to rupees
            'currency': self.currency,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

# ============================================================================
# WALLET & REFERRAL MODELS
# ============================================================================

class Wallet(db.Model):
    """Student wallet for cashback and referral rewards"""
    __tablename__ = "wallets"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), unique=True, nullable=False)
    wallet_uuid = db.Column(db.String(36), unique=True, default=generate_uuid, nullable=False)

    # Balance in paise
    balance = db.Column(db.Integer, default=0, nullable=False)
    
    # Limits
    total_earned = db.Column(db.Integer, default=0)  # Total cashback earned (lifetime)
    total_spent = db.Column(db.Integer, default=0)  # Total used from wallet
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    student = db.relationship("Student", back_populates="wallet")
    transactions = db.relationship("WalletTransaction", back_populates="wallet", lazy='dynamic', cascade="all, delete-orphan")
    
    __table_args__ = (
        CheckConstraint('balance >= 0', name='check_wallet_positive'),
    )
    
    def __repr__(self):
        return f'<Wallet {self.student_id} - Balance: {self.balance}>'
    
    def to_dict(self):
        return {
            'uuid': self.wallet_uuid,
            'balance': self.balance / 100,  # Convert to rupees
            'total_earned': self.total_earned / 100,
            'total_spent': self.total_spent / 100
        }

class WalletTransaction(db.Model):
    """Individual wallet transactions"""
    __tablename__ = "wallet_transactions"

    id = db.Column(db.Integer, primary_key=True)
    wallet_id = db.Column(db.Integer, db.ForeignKey("wallets.id", ondelete="CASCADE"), nullable=False, index=True)

    # Amount in paise
    amount = db.Column(db.Integer, nullable=False)
    transaction_type = db.Column(db.String(10), nullable=False)  # 'credit', 'debit'
    
    # Reason for transaction
    reason = db.Column(db.String(50), nullable=False)  # 'referral_bonus', 'booking_cashback', 'refund', 'booking_payment'
    description = db.Column(db.String(200))
    
    # Reference
    reference_id = db.Column(db.String(50))  # Booking ID, Referral Code, etc.
    
    # Balance after transaction (for auditing)
    balance_after = db.Column(db.Integer)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    wallet = db.relationship("Wallet", back_populates="transactions")
    
    __table_args__ = (
        Index('idx_wallet_transaction_type', 'wallet_id', 'transaction_type'),
    )
    
    def __repr__(self):
        return f'<WalletTransaction {self.id} - {self.transaction_type}>'

class ReferralConfig(db.Model):
    """Configuration for referral program"""
    __tablename__ = "referral_config"
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Cashback amounts in paise
    referrer_bonus = db.Column(db.Integer, default=50000)  # ₹500 for referrer
    referee_bonus = db.Column(db.Integer, default=30000)  # ₹300 for new user
    
    # Conditions
    min_booking_amount = db.Column(db.Integer, default=100000)  # Minimum ₹1000 booking
    max_referrals_per_user = db.Column(db.Integer, default=50)  # Limit referrals
    
    # Validity
    is_active = db.Column(db.Boolean, default=True)
    valid_from = db.Column(db.DateTime, default=datetime.utcnow)
    valid_until = db.Column(db.DateTime)
    
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<ReferralConfig {self.id}>'

# ============================================================================
# WISHLIST & REVIEW MODELS
# ============================================================================

class Wishlist(db.Model):
    """Student wishlist for saving favorite hostels"""
    __tablename__ = "wishlist"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id", ondelete="CASCADE"), nullable=False, index=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    student = db.relationship("Student", back_populates="wishlist")
    hostel = db.relationship("Hostel", back_populates="wishlist_entries")
    
    __table_args__ = (
        Index('idx_wishlist_student_hostel', 'student_id', 'hostel_id', unique=True),
    )
    
    def __repr__(self):
        return f'<Wishlist {self.student_id} - {self.hostel_id}>'

class Review(db.Model):
    """Student reviews for hostels"""
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id", ondelete="CASCADE"), nullable=False, index=True)

    # Review content
    rating = db.Column(db.Integer, nullable=False)  # 1 to 5
    review_text = db.Column(db.Text)
    
    # Specific ratings (optional)
    cleanliness_rating = db.Column(db.Integer)  # 1 to 5
    food_rating = db.Column(db.Integer)
    staff_rating = db.Column(db.Integer)
    location_rating = db.Column(db.Integer)
    
    # Admin moderation
    is_approved = db.Column(db.Boolean, default=False, index=True)
    is_featured = db.Column(db.Boolean, default=False)  # Show on homepage
    admin_notes = db.Column(db.Text)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    approved_at = db.Column(db.DateTime)
    
    # Relationships
    student = db.relationship("Student", back_populates="reviews")
    hostel = db.relationship("Hostel", back_populates="reviews")
    
    __table_args__ = (
        Index('idx_review_hostel_approved', 'hostel_id', 'is_approved'),
        CheckConstraint('rating >= 1 AND rating <= 5', name='check_rating_range'),
    )
    
    def __repr__(self):
        return f'<Review {self.student_id} - {self.hostel_id} - {self.rating}★>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'student_name': self.student.name if self.student else 'Anonymous',
            'rating': self.rating,
            'review_text': self.review_text,
            'created_at': self.created_at.isoformat(),
            'is_approved': self.is_approved
        }

# ============================================================================
# NOTIFICATION MODEL
# ============================================================================

class Notification(db.Model):
    """Push notifications for students"""
    __tablename__ = "notifications"
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Notification content
    title = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(30))  # 'booking', 'offer', 'payment', 'referral'
    
    # Deep linking
    action_url = db.Column(db.String(200))  # URL to open when clicked
    reference_id = db.Column(db.String(50))  # Booking ID, Hostel ID, etc.
    
    # Status
    is_read = db.Column(db.Boolean, default=False, index=True)
    is_sent = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    read_at = db.Column(db.DateTime)
    sent_at = db.Column(db.DateTime)
    
    # Relationships
    student = db.relationship("Student", back_populates="notifications")
    
    __table_args__ = (
        Index('idx_notification_student_read', 'student_id', 'is_read'),
    )
    
    def __repr__(self):
        return f'<Notification {self.title}>'

# ============================================================================
# ADMIN MODELS
# ============================================================================

class Admin(db.Model):
    """Admin users for managing the platform"""
    __tablename__ = "admins"
    
    id = db.Column(db.Integer, primary_key=True)
    admin_uuid = db.Column(db.String(36), unique=True, default=generate_uuid, nullable=False)
    
    # Credentials
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(200), nullable=False)  # Hashed password for admin
    phone = db.Column(db.String(15), unique=True, index=True)
    email = db.Column(db.String(120), unique=True)
    
    # Personal info
    full_name = db.Column(db.String(100))
    
    # Roles & Permissions
    role = db.Column(db.String(20), default='admin')  # 'super_admin', 'admin', 'moderator'
    permissions = db.Column(db.JSON, default=list)  # ['manage_hostels', 'manage_users', 'manage_bookings']
    
    # Status
    is_active = db.Column(db.Boolean, default=True, index=True)
    is_super_admin = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login_at = db.Column(db.DateTime)
    
    # Relationships
    activity_logs = db.relationship("AdminActivityLog", back_populates="admin", lazy='dynamic', cascade="all, delete-orphan")
    
    def __repr__(self):
        return f'<Admin {self.username}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'uuid': self.admin_uuid,
            'username': self.username,
            'full_name': self.full_name,
            'role': self.role,
            'is_active': self.is_active
        }

class AdminActivityLog(db.Model):
    """Log all admin actions for auditing"""
    __tablename__ = "admin_activity_logs"
    
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey("admins.id", ondelete="SET NULL"), index=True)
    
    # Action details
    action_type = db.Column(db.String(50), nullable=False)  # 'create_hostel', 'approve_review', 'update_booking'
    action_description = db.Column(db.Text)
    
    # Target entity
    entity_type = db.Column(db.String(30))  # 'hostel', 'booking', 'student'
    entity_id = db.Column(db.Integer)
    
    # Metadata
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(200))
    request_data = db.Column(db.JSON)  # Store request payload
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    admin = db.relationship("Admin", back_populates="activity_logs")
    
    __table_args__ = (
        Index('idx_activity_admin_action', 'admin_id', 'action_type'),
        Index('idx_activity_entity', 'entity_type', 'entity_id'),
    )
    
    def __repr__(self):
        return f'<AdminActivityLog {self.action_type}>'

# ============================================================================
# SEARCH & ANALYTICS MODELS (Optional but useful)
# ============================================================================

class SearchQuery(db.Model):
    """Track search queries for analytics"""
    __tablename__ = "search_queries"
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Query details
    query_text = db.Column(db.String(200), index=True)
    city = db.Column(db.String(50), index=True)
    locality = db.Column(db.String(100))
    
    # Filters applied
    hostel_type = db.Column(db.String(20))
    min_rent = db.Column(db.Integer)
    max_rent = db.Column(db.Integer)
    
    # Results
    results_count = db.Column(db.Integer, default=0)
    
    # User info (optional)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="SET NULL"))
    ip_address = db.Column(db.String(50))
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    __table_args__ = (
        Index('idx_search_city_locality', 'city', 'locality'),
    )
    
    def __repr__(self):
        return f'<SearchQuery {self.query_text}>'

class HostelView(db.Model):
    """Track hostel page views for analytics"""
    __tablename__ = "hostel_views"
    
    id = db.Column(db.Integer, primary_key=True)
    hostel_id = db.Column(db.Integer, db.ForeignKey("hostels.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="SET NULL"))
    
    # Tracking info
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(200))
    referrer = db.Column(db.String(200))  # Where they came from
    
    # Session info
    session_id = db.Column(db.String(100))
    time_spent = db.Column(db.Integer)  # Seconds spent on page
    
    viewed_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    __table_args__ = (
        Index('idx_hostel_view_hostel_date', 'hostel_id', 'viewed_at'),
    )
    
    def __repr__(self):
        return f'<HostelView {self.hostel_id}>'

# ============================================================================
# OFFER & PROMOTION MODELS (For marketing campaigns)
# ============================================================================

class Offer(db.Model):
    """Special offers and promotional campaigns"""
    __tablename__ = "offers"
    
    id = db.Column(db.Integer, primary_key=True)
    offer_code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    
    # Offer details
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    
    # Discount
    discount_type = db.Column(db.String(20))  # 'percentage', 'fixed'
    discount_value = db.Column(db.Integer)  # Percentage or amount in paise
    max_discount = db.Column(db.Integer)  # Max discount in paise (for percentage type)
    
    # Conditions
    min_booking_amount = db.Column(db.Integer)  # Minimum booking amount in paise
    applicable_cities = db.Column(db.JSON, default=list)  # ['Patna', 'Kota']
    applicable_hostel_types = db.Column(db.JSON, default=list)  # ['boys', 'girls']
    
    # Usage limits
    max_uses = db.Column(db.Integer)  # Total uses allowed
    max_uses_per_user = db.Column(db.Integer, default=1)
    current_uses = db.Column(db.Integer, default=0)
    
    # Validity
    is_active = db.Column(db.Boolean, default=True, index=True)
    valid_from = db.Column(db.DateTime, default=datetime.utcnow)
    valid_until = db.Column(db.DateTime)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Offer {self.offer_code}>'
    
    def is_valid(self):
        """Check if offer is currently valid"""
        now = datetime.utcnow()
        if not self.is_active:
            return False
        if self.valid_from and self.valid_from > now:
            return False
        if self.valid_until and self.valid_until < now:
            return False
        if self.max_uses and self.current_uses >= self.max_uses:
            return False
        return True

class OfferUsage(db.Model):
    """Track offer code usage"""
    __tablename__ = "offer_usage"
    
    id = db.Column(db.Integer, primary_key=True)
    offer_id = db.Column(db.Integer, db.ForeignKey("offers.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("bookings.id", ondelete="CASCADE"))
    
    discount_applied = db.Column(db.Integer)  # Actual discount in paise
    
    used_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    __table_args__ = (
        Index('idx_offer_usage_student', 'offer_id', 'student_id'),
    )
    
    def __repr__(self):
        return f'<OfferUsage {self.offer_id} - {self.student_id}>'

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def init_db(app):
    """Initialize database with app context"""
    db.init_app(app)
    
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Create default facilities if not exist
        default_facilities = [
            {'name': 'WiFi', 'icon': '📶', 'category': 'basic'},
            {'name': 'Food', 'icon': '🍽️', 'category': 'basic'},
            {'name': 'AC', 'icon': '❄️', 'category': 'premium'},
            {'name': 'Laundry', 'icon': '👕', 'category': 'basic'},
            {'name': 'Hot Water', 'icon': '🚿', 'category': 'basic'},
            {'name': 'Power Backup', 'icon': '🔋', 'category': 'basic'},
            {'name': 'CCTV', 'icon': '📹', 'category': 'security'},
            {'name': 'Security Guard', 'icon': '🛡️', 'category': 'security'},
            {'name': 'Parking', 'icon': '🅿️', 'category': 'basic'},
            {'name': 'Study Room', 'icon': '📚', 'category': 'premium'},
            {'name': 'Gym', 'icon': '💪', 'category': 'premium'},
            {'name': 'Common TV', 'icon': '📺', 'category': 'basic'},
            {'name': 'RO Water', 'icon': '💧', 'category': 'basic'},
            {'name': 'Refrigerator', 'icon': '🧊', 'category': 'basic'},
        ]
        
        for facility_data in default_facilities:
            if not Facility.query.filter_by(name=facility_data['name']).first():
                facility = Facility(**facility_data)
                db.session.add(facility)
        
        # Create default cities if not exist
        default_cities = [
            {'name': 'Patna', 'state': 'Bihar', 'display_order': 1},
            {'name': 'Kota', 'state': 'Rajasthan', 'display_order': 2},
            {'name': 'Lucknow', 'state': 'Uttar Pradesh', 'display_order': 3},
            {'name': 'Gorakhpur', 'state': 'Uttar Pradesh', 'display_order': 4},
        ]
        
        for city_data in default_cities:
            if not City.query.filter_by(name=city_data['name']).first():
                city = City(**city_data)
                db.session.add(city)
        
        # Create default referral config if not exist
        if not ReferralConfig.query.first():
            config = ReferralConfig(
                referrer_bonus=50000,  # ₹500
                referee_bonus=30000,   # ₹300
                min_booking_amount=100000,  # ₹1000
                max_referrals_per_user=50,
                is_active=True
            )
            db.session.add(config)
        
        db.session.commit()
        print("✅ Database initialized successfully!")

# ============================================================================
# UTILITY FUNCTIONS FOR MONEY CONVERSION
# ============================================================================

def rupees_to_paise(rupees):
    """Convert rupees to paise (for storage)"""
    return int(float(rupees) * 100)

def paise_to_rupees(paise):
    """Convert paise to rupees (for display)"""
    return round(paise / 100, 2)

# ============================================================================
# END OF MODELS
# ============================================================================