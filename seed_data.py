"""
Seed Script for Hostelo Hub Database
Populates all tables with realistic dummy data spanning last 90 days
Run: python seed.py
"""

import random
from datetime import datetime, timedelta
from faker import Faker
from models import (
    db, Student, OTP, SavedLocation, City, Locality, Hostel, HostelOwner,
    HostelOwnerMap, Facility, HostelFacility, HostelRule, HostelPhoto,
    Booking, Transaction, Wallet, WalletTransaction, ReferralConfig,
    Wishlist, Review, Notification, Admin, AdminActivityLog, SearchQuery,
    HostelView, Offer, OfferUsage, rupees_to_paise, generate_referral_code
)

fake = Faker('en_IN')  # Indian locale for realistic names and addresses

# ============================================================================
# CONFIGURATION
# ============================================================================

# Phase 1 Cities with their localities
CITIES_DATA = {
    'Patna': {
        'state': 'Bihar',
        'localities': [
            {'name': 'Boring Road', 'pincode': '800001', 'coachings': ['Super 30', 'Vidyasthali', 'Narayana']},
            {'name': 'Kankarbagh', 'pincode': '800020', 'coachings': ['Allen', 'Aakash', 'FIITJEE']},
            {'name': 'Raja Bazar', 'pincode': '800014', 'coachings': ['Career Point', 'Motion', 'Resonance']},
            {'name': 'Patliputra', 'pincode': '800013', 'coachings': ['Vidyamandir', 'Bansal Classes']},
            {'name': 'Bailey Road', 'pincode': '800014', 'coachings': ['Sri Chaitanya', 'PACE']},
            {'name': 'Danapur', 'pincode': '801503', 'coachings': ['Brilliant Tutorials', 'Career Launcher']},
        ]
    },
    'Kota': {
        'state': 'Rajasthan',
        'localities': [
            {'name': 'Talwandi', 'pincode': '324005', 'coachings': ['Allen', 'Resonance', 'Vibrant']},
            {'name': 'Dadabari', 'pincode': '324009', 'coachings': ['Bansal Classes', 'Career Point', 'Motion']},
            {'name': 'Vigyan Nagar', 'pincode': '324005', 'coachings': ['FIITJEE', 'Aakash', 'Narayana']},
            {'name': 'Mahaveer Nagar', 'pincode': '324007', 'coachings': ['Resonance', 'Allen', 'Vibrant']},
            {'name': 'Indra Vihar', 'pincode': '324008', 'coachings': ['Career Point', 'Motion', 'Unacademy']},
            {'name': 'Rangbari', 'pincode': '324001', 'coachings': ['Bansal Classes', 'FIITJEE', 'Sri Chaitanya']},
        ]
    },
    'Lucknow': {
        'state': 'Uttar Pradesh',
        'localities': [
            {'name': 'Hazratganj', 'pincode': '226001', 'coachings': ['Career Launcher', 'TIME', 'IMS']},
            {'name': 'Gomti Nagar', 'pincode': '226010', 'coachings': ['Allen', 'Aakash', 'FIITJEE']},
            {'name': 'Alambagh', 'pincode': '226005', 'coachings': ['Resonance', 'Vidyamandir', 'Motion']},
            {'name': 'Indira Nagar', 'pincode': '226016', 'coachings': ['Career Point', 'Narayana', 'Sri Chaitanya']},
            {'name': 'Aliganj', 'pincode': '226024', 'coachings': ['Allen', 'Bansal Classes', 'PACE']},
            {'name': 'Mahanagar', 'pincode': '226006', 'coachings': ['Motion', 'Vibrant', 'FIITJEE']},
        ]
    },
    'Gorakhpur': {
        'state': 'Uttar Pradesh',
        'localities': [
            {'name': 'Civil Lines', 'pincode': '273001', 'coachings': ['Career Point', 'Aakash', 'Allen']},
            {'name': 'Golghar', 'pincode': '273004', 'coachings': ['Motion', 'Resonance', 'Vidyamandir']},
            {'name': 'Rapti Nagar', 'pincode': '273001', 'coachings': ['FIITJEE', 'Narayana', 'Sri Chaitanya']},
            {'name': 'Medical College', 'pincode': '273013', 'coachings': ['Allen', 'Career Launcher', 'TIME']},
            {'name': 'Railway Colony', 'pincode': '273012', 'coachings': ['Bansal Classes', 'Motion', 'Vibrant']},
            {'name': 'University Area', 'pincode': '273009', 'coachings': ['PACE', 'Resonance', 'Unacademy']},
        ]
    }
}

# Hostel names templates
HOSTEL_PREFIXES = ['Shree', 'New', 'Royal', 'Modern', 'City', 'Student', 'Scholar', 'Bright', 
                   'Star', 'Golden', 'Silver', 'Grand', 'Prime', 'Elite', 'Comfort', 'Happy']
HOSTEL_SUFFIXES = ['Hostel', 'PG', 'Residence', 'Accommodation', 'House', 'Home', 'Inn']

# Common Indian student names
MALE_NAMES = ['Rahul', 'Amit', 'Raj', 'Vikram', 'Arjun', 'Rohan', 'Ankit', 'Karan', 'Vishal', 'Aditya',
              'Sanjay', 'Deepak', 'Nikhil', 'Abhishek', 'Ravi', 'Sandeep', 'Manoj', 'Ajay', 'Suresh', 'Vinay']
FEMALE_NAMES = ['Priya', 'Anjali', 'Neha', 'Pooja', 'Riya', 'Sneha', 'Kavya', 'Divya', 'Isha', 'Shreya',
                'Sakshi', 'Nikita', 'Swati', 'Megha', 'Rashmi', 'Pallavi', 'Shweta', 'Nisha', 'Jyoti', 'Rani']

# Facility categories
BASIC_FACILITIES = ['WiFi', 'Food', 'Hot Water', 'Laundry', 'Power Backup', 'RO Water', 'Common TV', 'Parking']
PREMIUM_FACILITIES = ['AC', 'Study Room', 'Gym', 'Refrigerator']
SECURITY_FACILITIES = ['CCTV', 'Security Guard']

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def random_date_in_range(start_date, end_date):
    """Generate random datetime between start and end date (handles reversed/equal bounds)."""
    if end_date <= start_date:
        return start_date
    delta_seconds = int((end_date - start_date).total_seconds())
    random_seconds = random.randint(0, delta_seconds)
    return start_date + timedelta(seconds=random_seconds)


def random_phone():
    """Generate random Indian phone number"""
    return f"{random.choice(['9', '8', '7'])}{random.randint(100000000, 999999999)}"

def random_email(name):
    """Generate email from name"""
    domains = ['gmail.com', 'yahoo.com', 'outlook.com', 'hotmail.com']
    return f"{name.lower().replace(' ', '')}{random.randint(100,999)}@{random.choice(domains)}"

# ============================================================================
# SEEDING FUNCTIONS
# ============================================================================

def seed_facilities():
    """Seed all facilities"""
    print("🔧 Seeding Facilities...")
    
    facilities_data = [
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
        {'name': 'Refrigerator', 'icon': '🧊', 'category': 'premium'},
    ]
    
    for facility_data in facilities_data:
        facility = Facility(**facility_data)
        db.session.add(facility)
    
    db.session.commit()
    print(f"   ✅ Created {len(facilities_data)} facilities")
    return Facility.query.all()


def seed_cities_and_localities():
    """Seed cities and their localities"""
    print("🏙️ Seeding Cities and Localities...")
    
    cities = {}
    localities = {}
    
    for city_name, city_info in CITIES_DATA.items():
        # Create city
        city = City(
            name=city_name,
            state=city_info['state'],
            is_active=True,
            display_order=list(CITIES_DATA.keys()).index(city_name) + 1
        )
        db.session.add(city)
        db.session.flush()  # Get city.id
        
        cities[city_name] = city
        localities[city_name] = []
        
        # Create localities for this city
        for idx, locality_data in enumerate(city_info['localities']):
            locality = Locality(
                city_id=city.id,
                name=locality_data['name'],
                pincode=locality_data['pincode'],
                popular_coachings=locality_data['coachings'],
                is_active=True,
                display_order=idx + 1
            )
            db.session.add(locality)
            db.session.flush()
            localities[city_name].append(locality)
    
    db.session.commit()
    
    total_localities = sum(len(locs) for locs in localities.values())
    print(f"   ✅ Created {len(cities)} cities with {total_localities} localities")
    
    return cities, localities


def seed_hostel_owners():
    """Seed hostel owners"""
    print("👤 Seeding Hostel Owners...")
    
    owners = []
    for i in range(50):  # 50 hostel owners
        owner = HostelOwner(
            owner_name=fake.name(),
            owner_phone=random_phone(),
            owner_email=fake.email(),
            owner_address=fake.address(),
            is_active=True
        )
        db.session.add(owner)
        owners.append(owner)
    
    db.session.commit()
    print(f"   ✅ Created {len(owners)} hostel owners")
    return owners


def seed_hostels(cities, localities, owners, facilities):
    """Seed hostels for all cities and localities"""
    print("🏠 Seeding Hostels...")
    
    hostels = []
    hostel_count_by_city = {
        'Patna': 45,
        'Kota': 120,
        'Lucknow': 78,
        'Gorakhpur': 32
    }
    
    start_date = datetime.utcnow() - timedelta(days=90)
    
    for city_name, count in hostel_count_by_city.items():
        city = cities[city_name]
        city_localities = localities[city_name]
        
        for _ in range(count):
            locality = random.choice(city_localities)
            
            # Generate hostel name
            hostel_name = f"{random.choice(HOSTEL_PREFIXES)} {locality.name} {random.choice(HOSTEL_SUFFIXES)}"
            
            # Random rent between 3000-10000
            rent = random.randint(3000, 10000)
            total_capacity = random.randint(20, 100)
            vacancy = random.randint(0, total_capacity // 3)
            
            hostel = Hostel(
                name=hostel_name,
                hostel_type=random.choice(['boys', 'girls']),
                hostel_address=f"{fake.street_address()}, {locality.name}, {city_name}",
                city_id=city.id,
                locality_id=locality.id,
                city=city_name,
                locality=locality.name,
                pincode=locality.pincode,
                rent_amount=rupees_to_paise(rent),
                security_deposit=rupees_to_paise(rent * 2),
                rent_type='monthly',
                total_capacity=total_capacity,
                vacancy=vacancy,
                rating_avg=round(random.uniform(3.5, 5.0), 1),
                rating_count=random.randint(5, 50),
                is_featured=random.choice([True, False]) if random.random() > 0.7 else False,
                is_verified=True,
                is_active=True,
                description=f"Well-maintained hostel in {locality.name}, near {random.choice(locality.popular_coachings)}. Safe and comfortable accommodation for students.",
                short_description=f"Comfortable hostel near {random.choice(locality.popular_coachings)}",
                registered_at=random_date_in_range(start_date, datetime.utcnow())
            )
            db.session.add(hostel)
            db.session.flush()
            
            # Assign owner
            owner = random.choice(owners)
            owner_map = HostelOwnerMap(
                hostel_id=hostel.id,
                owner_id=owner.id,
                ownership_percentage=100,
                is_primary=True
            )
            db.session.add(owner_map)
            
            # Add facilities
            num_facilities = random.randint(6, 12)
            selected_facilities = random.sample(facilities, num_facilities)
            for facility in selected_facilities:
                hf = HostelFacility(
                    hostel_id=hostel.id,
                    facility_id=facility.id,
                    is_available=True
                )
                db.session.add(hf)
            
            # Add rules
            rules = [
                "No smoking inside premises",
                "Visitors allowed till 9 PM only",
                "Maintain cleanliness in common areas",
                "No loud music after 10 PM",
                "Entry gate closes at 11 PM"
            ]
            for idx, rule_text in enumerate(random.sample(rules, random.randint(3, 5))):
                rule = HostelRule(
                    hostel_id=hostel.id,
                    rule_text=rule_text,
                    display_order=idx
                )
                db.session.add(rule)
            
            # Add photos
            photo_types = ['cover', 'room', 'room', 'facility', 'general']
            for idx, photo_type in enumerate(photo_types):
                photo = HostelPhoto(
                    hostel_id=hostel.id,
                    photo_url=f"https://picsum.photos/800/600?random={hostel.id}{idx}",
                    photo_type=photo_type,
                    display_order=idx
                )
                db.session.add(photo)
            
            hostels.append(hostel)
    
    db.session.commit()
    print(f"   ✅ Created {len(hostels)} hostels across all cities")
    return hostels


def seed_students(cities, localities):
    """Seed students with referral chain"""
    print("👨‍🎓 Seeding Students...")
    
    students = []
    start_date = datetime.utcnow() - timedelta(days=90)
    
    # Create 500 students
    for i in range(500):
        # Pick random city and locality
        city_name = random.choice(list(cities.keys()))
        city = cities[city_name]
        locality = random.choice(localities[city_name])
        
        # Gender and name
        is_male = random.choice([True, False])
        name = random.choice(MALE_NAMES if is_male else FEMALE_NAMES) + ' ' + fake.last_name()
        
        # Random registration date
        created_at = random_date_in_range(start_date, datetime.utcnow())
        
        student = Student(
            name=name,
            phone=random_phone(),
            email=random_email(name) if random.random() > 0.3 else None,
            city=city_name,
            locality=locality.name,
            pincode=locality.pincode,
            coaching_institute=random.choice(locality.popular_coachings) if random.random() > 0.2 else None,
            referral_code=generate_referral_code(),
            is_active=True,
            is_verified=True,
            account_created_at=created_at,
            last_login_at=random_date_in_range(created_at, datetime.utcnow())
        )
        db.session.add(student)
        db.session.flush()
        
        # Create wallet for student
        wallet = Wallet(
            student_id=student.id,
            balance=0,
            total_earned=0,
            total_spent=0
        )
        db.session.add(wallet)
        
        students.append(student)
    
    db.session.commit()
    
    # Setup referral chain (30% of students were referred)
    print("   🔗 Setting up referral chains...")
    referred_students = random.sample(students, int(len(students) * 0.3))
    
    for student in referred_students:
        # Random referrer who joined before this student
        possible_referrers = [s for s in students if s.account_created_at < student.account_created_at and s.id != student.id]
        if possible_referrers:
            referrer = random.choice(possible_referrers)
            student.referred_by_code = referrer.referral_code
    
    db.session.commit()
    print(f"   ✅ Created {len(students)} students with referral chains")
    return students


def seed_bookings_and_transactions(students, hostels):
    """Seed bookings and payment transactions"""
    print("📋 Seeding Bookings and Transactions...")
    
    bookings = []
    transactions = []
    start_date = datetime.utcnow() - timedelta(days=90)
    
    # Create 300 bookings
    for _ in range(300):
        student = random.choice(students)
        hostel = random.choice(hostels)
        
        # Booking date after student registration
        booking_date = random_date_in_range(
            max(student.account_created_at, start_date),
            datetime.utcnow()
        )
        
        booking_amount = hostel.rent_amount
        advance_paid = rupees_to_paise(random.choice([500, 1000, 2000, 3000]))
        
        # Random status
        status_weights = [
            ('confirmed', 0.6),
            ('completed', 0.2),
            ('pending', 0.15),
            ('cancelled', 0.05)
        ]
        booking_status = random.choices(
            [s[0] for s in status_weights],
            weights=[s[1] for s in status_weights]
        )[0]
        
        # Create transaction first
        transaction = Transaction(
            payment_gateway='razorpay',
            payment_gateway_id=f"pay_{fake.uuid4()[:20]}",
            payment_method=random.choice(['upi', 'card', 'netbanking']),
            amount=advance_paid,
            status='success' if booking_status in ['confirmed', 'completed'] else 'pending',
            verification_status=booking_status in ['confirmed', 'completed'],
            created_at=booking_date,
            verified_at=booking_date + timedelta(minutes=2) if booking_status in ['confirmed', 'completed'] else None
        )
        db.session.add(transaction)
        db.session.flush()
        
        # Create booking
        booking = Booking(
            student_id=student.id,
            hostel_id=hostel.id,
            booking_status=booking_status,
            booking_date=booking_date,
            check_in_date=(booking_date + timedelta(days=random.randint(5, 15))).date(),
            booking_amount=booking_amount,
            advance_paid=advance_paid,
            remaining_amount=booking_amount - advance_paid,
            transaction_id=transaction.id,
            cancelled_at=booking_date + timedelta(days=random.randint(1, 5)) if booking_status == 'cancelled' else None
        )
        db.session.add(booking)
        
        bookings.append(booking)
        transactions.append(transaction)
    
    db.session.commit()
    print(f"   ✅ Created {len(bookings)} bookings with transactions")
    return bookings, transactions


def seed_wallet_transactions(students, bookings):
    """Seed wallet transactions for referrals and cashbacks"""
    print("💰 Seeding Wallet Transactions...")
    
    wallet_transactions = []
    
    # Process referral bonuses
    for student in students:
        if student.referred_by_code:
            # Find referrer
            referrer = Student.query.filter_by(referral_code=student.referred_by_code).first()
            if referrer and referrer.wallet:
                # Check if referred student has made a booking
                student_bookings = [b for b in bookings if b.student_id == student.id and b.booking_status in ['confirmed', 'completed']]
                
                if student_bookings:
                    first_booking = min(student_bookings, key=lambda x: x.booking_date)
                    
                    # Referrer gets ₹500
                    referrer_bonus = rupees_to_paise(500)
                    referrer.wallet.balance += referrer_bonus
                    referrer.wallet.total_earned += referrer_bonus
                    
                    wt = WalletTransaction(
                        wallet_id=referrer.wallet.id,
                        amount=referrer_bonus,
                        transaction_type='credit',
                        reason='referral_bonus',
                        description=f'Referral bonus for {student.name}',
                        reference_id=student.referral_code,
                        balance_after=referrer.wallet.balance,
                        created_at=first_booking.booking_date + timedelta(hours=1)
                    )
                    db.session.add(wt)
                    wallet_transactions.append(wt)
                    
                    # Referee gets ₹300
                    referee_bonus = rupees_to_paise(300)
                    student.wallet.balance += referee_bonus
                    student.wallet.total_earned += referee_bonus
                    
                    wt2 = WalletTransaction(
                        wallet_id=student.wallet.id,
                        amount=referee_bonus,
                        transaction_type='credit',
                        reason='booking_cashback',
                        description='First booking cashback',
                        reference_id=first_booking.booking_uuid,
                        balance_after=student.wallet.balance,
                        created_at=first_booking.booking_date + timedelta(hours=1)
                    )
                    db.session.add(wt2)
                    wallet_transactions.append(wt2)
    
    # Random cashback for some confirmed bookings
    confirmed_bookings = [b for b in bookings if b.booking_status == 'confirmed']
    cashback_bookings = random.sample(confirmed_bookings, min(50, len(confirmed_bookings)))
    
    for booking in cashback_bookings:
        student = Student.query.get(booking.student_id)
        cashback_amount = rupees_to_paise(random.choice([100, 200, 300]))
        
        student.wallet.balance += cashback_amount
        student.wallet.total_earned += cashback_amount
        
        wt = WalletTransaction(
            wallet_id=student.wallet.id,
            amount=cashback_amount,
            transaction_type='credit',
            reason='booking_cashback',
            description='Special offer cashback',
            reference_id=booking.booking_uuid,
            balance_after=student.wallet.balance,
            created_at=booking.booking_date + timedelta(days=1)
        )
        db.session.add(wt)
        wallet_transactions.append(wt)
    
    # Some students used wallet for payment
    students_with_balance = [s for s in students if s.wallet.balance > 0]
    for _ in range(min(20, len(students_with_balance))):
        student = random.choice(students_with_balance)
        use_amount = min(student.wallet.balance, rupees_to_paise(random.randint(200, 500)))
        
        student.wallet.balance -= use_amount
        student.wallet.total_spent += use_amount
        
        wt = WalletTransaction(
            wallet_id=student.wallet.id,
            amount=use_amount,
            transaction_type='debit',
            reason='booking_payment',
            description='Used wallet balance for booking',
            balance_after=student.wallet.balance,
            created_at=random_date_in_range(datetime.utcnow() - timedelta(days=60), datetime.utcnow())
        )
        db.session.add(wt)
        wallet_transactions.append(wt)
    
    db.session.commit()
    print(f"   ✅ Created {len(wallet_transactions)} wallet transactions")
    return wallet_transactions


def seed_wishlist_and_reviews(students, hostels):
    """Seed wishlists and reviews"""
    print("⭐ Seeding Wishlists and Reviews...")
    
    wishlists = []
    reviews = []
    
    # Each student adds 2-5 hostels to wishlist
    for student in random.sample(students, int(len(students) * 0.4)):
        num_wishlist = random.randint(2, 5)
        selected_hostels = random.sample(hostels, num_wishlist)
        
        for hostel in selected_hostels:
            wishlist = Wishlist(
                student_id=student.id,
                hostel_id=hostel.id,
                created_at=random_date_in_range(student.account_created_at, datetime.utcnow())
            )
            db.session.add(wishlist)
            wishlists.append(wishlist)
    
    # Reviews from students who booked
    completed_bookings = Booking.query.filter_by(booking_status='completed').all()
    
    for booking in random.sample(completed_bookings, min(100, len(completed_bookings))):
        rating = random.randint(3, 5)
        
        review_texts = {
            5: ["Excellent hostel! Highly recommended.", "Amazing experience, very clean and safe.", "Best hostel I've stayed in!"],
            4: ["Good hostel, satisfied with facilities.", "Nice place, friendly staff.", "Overall good experience."],
            3: ["Average hostel, could be better.", "Okay for the price.", "Decent accommodation."]
        }
        
        review = Review(
            student_id=booking.student_id,
            hostel_id=booking.hostel_id,
            rating=rating,
            review_text=random.choice(review_texts.get(rating, ["Good hostel."])),
            cleanliness_rating=rating,
            food_rating=random.randint(rating-1, 5),
            staff_rating=random.randint(rating-1, 5),
            location_rating=random.randint(rating-1, 5),
            is_approved=True,
            created_at=booking.booking_date + timedelta(days=random.randint(7, 30)),
            approved_at=booking.booking_date + timedelta(days=random.randint(8, 32))
        )
        db.session.add(review)
        reviews.append(review)
    
    db.session.commit()
    print(f"   ✅ Created {len(wishlists)} wishlist entries and {len(reviews)} reviews")
    return wishlists, reviews


def seed_notifications(students):
    """Seed notifications"""
    print("🔔 Seeding Notifications...")
    
    notifications = []
    notification_templates = [
        {'type': 'booking', 'title': 'Booking Confirmed', 'message': 'Your hostel booking has been confirmed!'},
        {'type': 'offer', 'title': 'Special Offer', 'message': 'Get 20% off on your next booking!'},
        {'type': 'referral', 'title': 'Referral Bonus', 'message': 'You earned ₹500 referral bonus!'},
        {'type': 'payment', 'title': 'Payment Successful', 'message': 'Your payment has been processed successfully.'},
    ]
    
    for student in random.sample(students, int(len(students) * 0.6)):
        num_notifications = random.randint(2, 6)
        
        for _ in range(num_notifications):
            template = random.choice(notification_templates)
            created_at = random_date_in_range(student.account_created_at, datetime.utcnow())

            notification = Notification(
                student_id=student.id,
                title=template['title'],
                message=template['message'],
                notification_type=template['type'],
                is_read=random.choice([True, False]) if random.random() > 0.6 else False,
                created_at=created_at
            )
            db.session.add(notification)
            notifications.append(notification)
    
    db.session.commit()
    print(f"   ✅ Created {len(notifications)} notifications")
    return notifications


def seed_search_queries(students):
    """Seed search queries made by students (and anonymous users)"""
    print("🔎 Seeding Search Queries...")
    queries = []
    start_date = datetime.utcnow() - timedelta(days=90)
    phrases = [
        "hostel near", "pg in", "boys pg", "girls pg", "ac hostel", "hostel with food",
        "hostel near coaching", "cheap hostel", "premium pg", "hostel with wifi"
    ]
    for _ in range(400):
        student = random.choice(students) if random.random() > 0.3 else None
        query_text = f"{random.choice(phrases)} {random.choice(list(CITIES_DATA.keys()))}"
        sq = SearchQuery(
            query_text=query_text,
            student_id=student.id if student else None,
            created_at=random_date_in_range(start_date, datetime.utcnow())
        )
        db.session.add(sq)
        queries.append(sq)
    
    db.session.commit()
    print(f"   ✅ Created {len(queries)} search queries")
    return queries

def seed_hostel_views(students, hostels):
    """Seed hostel view events"""
    print("👀 Seeding Hostel Views...")
    views = []
    start_date = datetime.utcnow() - timedelta(days=90)
    
    for _ in range(1200):
        hostel = random.choice(hostels)
        student = random.choice(students) if random.random() > 0.5 else None
        viewed_at = random_date_in_range(start_date, datetime.utcnow())
        
        # Build kwargs only for attributes that exist on the model to avoid TypeError
        kwargs = {}
        if hasattr(HostelView, 'hostel_id'):
            kwargs['hostel_id'] = hostel.id
        if hasattr(HostelView, 'student_id'):
            kwargs['student_id'] = student.id if student else None
        if hasattr(HostelView, 'created_at'):
            kwargs['created_at'] = viewed_at
        if hasattr(HostelView, 'device'):
            kwargs['device'] = random.choice(['mobile', 'web'])
        
        try:
            hv = HostelView(**kwargs)
            db.session.add(hv)
            views.append(hv)
        except TypeError:
            # Fallback: try minimal constructor (hostel_id, student_id)
            fallback_kwargs = {'hostel_id': hostel.id}
            if student:
                fallback_kwargs['student_id'] = student.id
            hv = HostelView(**fallback_kwargs)
            db.session.add(hv)
            views.append(hv)
    
    db.session.commit()
    print(f"   ✅ Created {len(views)} hostel view records")
    return views

def seed_offers_and_usage(students, bookings):
    """Seed offers and their usages (defensive against model column differences)"""
    print("🏷️  Seeding Offers and Offer Usages...")
    offers = []
    usages = []
    start_date = datetime.utcnow() - timedelta(days=60)

    sample_offers = [
        {'title': 'New User Offer', 'code': 'NEW20', 'discount_percent': 20, 'min_amount': 0},
        {'title': 'Festive Offer', 'code': 'FEST10', 'discount_percent': 10, 'min_amount': 1000},
        {'title': 'Summer Special', 'code': 'SUMMER15', 'discount_percent': 15, 'min_amount': 2000},
        {'title': 'Referral Boost', 'code': 'REF50', 'discount_percent': 50, 'min_amount': 0},
        {'title': 'Cashback Deal', 'code': 'CB100', 'discount_percent': 5, 'min_amount': 5000},
    ]

    # determine available columns/attributes on Offer
    try:
        cols = set(Offer.__table__.columns.keys())
    except Exception:
        cols = set(dir(Offer))

    for idx, od in enumerate(sample_offers):
        kwargs = {}
        # title/name
        if 'title' in cols:
            kwargs['title'] = od['title']
        elif 'name' in cols:
            kwargs['name'] = od['title']

        # code-like field
        if 'code' in cols:
            kwargs['code'] = od['code']
        elif 'promo_code' in cols:
            kwargs['promo_code'] = od['code']

        # discount field
        if 'discount_percent' in cols:
            kwargs['discount_percent'] = od['discount_percent']
        elif 'discount' in cols:
            kwargs['discount'] = od['discount_percent']

        # min amount
        if 'min_booking_amount' in cols:
            kwargs['min_booking_amount'] = rupees_to_paise(od['min_amount'])
        elif 'min_amount' in cols:
            kwargs['min_amount'] = rupees_to_paise(od['min_amount'])

        # validity and active
        if 'start_at' in cols:
            kwargs['start_at'] = start_date + timedelta(days=idx * 3)
        if 'end_at' in cols:
            kwargs['end_at'] = start_date + timedelta(days=idx * 3 + 30)
        if 'is_active' in cols:
            kwargs['is_active'] = True

        try:
            offer = Offer(**kwargs)
        except TypeError:
            # fallback to a minimal safe constructor
            try:
                offer = Offer(title=od['title']) if 'title' in cols else Offer()
            except Exception:
                # give up this offer
                continue

        db.session.add(offer)
        db.session.flush()
        offers.append(offer)

    # Apply some offers to random confirmed bookings
    applicable_bookings = [b for b in bookings if b.booking_status in ('confirmed', 'completed')]
    usable_bookings = random.sample(applicable_bookings, min(120, len(applicable_bookings)))
    # determine columns on OfferUsage
    try:
        ucols = set(OfferUsage.__table__.columns.keys())
    except Exception:
        ucols = set(dir(OfferUsage))

    for booking in usable_bookings:
        offer = random.choice(offers)
        # compute discount as percent of booking amount, safe integer
        disc_percent = getattr(offer, 'discount_percent', getattr(offer, 'discount', None))
        if disc_percent is None:
            discount = int(booking.booking_amount * 0.1)  # default 10%
        else:
            discount = int(booking.booking_amount * disc_percent / 100)

        ukwargs = {}
        if 'offer_id' in ucols:
            ukwargs['offer_id'] = offer.id
        if 'student_id' in ucols:
            ukwargs['student_id'] = booking.student_id
        if 'booking_id' in ucols:
            ukwargs['booking_id'] = booking.id
        if 'discount_amount' in ucols:
            ukwargs['discount_amount'] = discount
        elif 'discount' in ucols:
            ukwargs['discount'] = discount
        if 'used_at' in ucols:
            ukwargs['used_at'] = booking.booking_date + timedelta(minutes=random.randint(5, 120))
        elif 'created_at' in ucols:
            ukwargs['created_at'] = booking.booking_date + timedelta(minutes=random.randint(5, 120))

        try:
            usage = OfferUsage(**ukwargs)
        except Exception:
            # fallback to minimal usage record
            try:
                usage = OfferUsage(offer_id=offer.id, student_id=booking.student_id, booking_id=booking.id)
            except Exception:
                continue

        db.session.add(usage)
        usages.append(usage)

    db.session.commit()
    print(f"   ✅ Created {len(offers)} offers and {len(usages)} usages")
    return offers, usages

def seed_otps_and_saved_locations(students):
    """Seed OTPs and saved locations for some students"""
    print("🔑 Seeding OTPs and Saved Locations...")
    otps = []
    saved_locations = []
    
    for student in random.sample(students, int(len(students) * 0.25)):
        created_at = random_date_in_range(student.account_created_at, datetime.utcnow())
        otp_code = random.randint(100000, 999999)
        otp = OTP(
            phone=student.phone,
            code=str(otp_code),
            created_at=created_at,
            expires_at=created_at + timedelta(minutes=5),
            is_verified=random.random() > 0.5
        )
        db.session.add(otp)
        otps.append(otp)
        
        # Add a home and college saved location for some students
        if random.random() > 0.4:
            sl_home = SavedLocation(
                student_id=student.id,
                name='Home',
                address=fake.address(),
                latitude=float(fake.latitude()),
                longitude=float(fake.longitude()),
                created_at=created_at
            )
            db.session.add(sl_home)
            saved_locations.append(sl_home)
        if random.random() > 0.6:
            sl_college = SavedLocation(
                student_id=student.id,
                name='College',
                address=random.choice(student.coaching_institute or ['Nearby Coaching', 'Local Institute']),
                latitude=float(fake.latitude()),
                longitude=float(fake.longitude()),
                created_at=created_at
            )
            db.session.add(sl_college)
            saved_locations.append(sl_college)
    
    db.session.commit()
    print(f"   ✅ Created {len(otps)} OTPs and {len(saved_locations)} saved locations")
    return otps, saved_locations


def seed_admins_and_logs():
    """Seed admin users and activity logs"""
    print("🛠️  Seeding Admins and Admin Activity Logs...")
    admins = []
    logs = []
    
    admin = Admin(
        username='superadmin',
        email='admin@hostelohub.local',
        full_name='Super Admin',
        is_active=True
    )
    db.session.add(admin)
    db.session.flush()
    admins.append(admin)
    
    activities = [
        "Created initial seed data",
        "Reviewed reported hostels",
        "Adjusted featured hostel list",
        "Updated referral config",
        "Cleared spam notifications"
    ]
    for act in activities:
        log = AdminActivityLog(
            admin_id=admin.id,
            activity=act,
            ip_address=fake.ipv4(),
            created_at=datetime.utcnow() - timedelta(days=random.randint(0, 30))
        )
        db.session.add(log)
        logs.append(log)
    
    db.session.commit()
    print(f"   ✅ Created {len(admins)} admin(s) and {len(logs)} activity logs")
    return admins, logs


def seed_all():
    """Run all seeding steps in a sensible order"""
    print("🚀 Starting full DB seed...")
    facilities = seed_facilities()
    cities, localities = seed_cities_and_localities()
    owners = seed_hostel_owners()
    hostels = seed_hostels(cities, localities, owners, facilities)
    students = seed_students(cities, localities)
    bookings, transactions = seed_bookings_and_transactions(students, hostels)
    wallet_transactions = seed_wallet_transactions(students, bookings)
    wishlists, reviews = seed_wishlist_and_reviews(students, hostels)
    notifications = seed_notifications(students)
    search_queries = seed_search_queries(students)
    hostel_views = seed_hostel_views(students, hostels)
    offers, offer_usages = seed_offers_and_usage(students, bookings)
    otps, saved_locations = seed_otps_and_saved_locations(students)
    admins, admin_logs = seed_admins_and_logs()
    
    print("🎉 DB seeding complete!")


if __name__ == '__main__':
    seed_all()