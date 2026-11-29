import os
from datetime import datetime, timedelta
from config import Config
from models import db, User, OldAgeHome, Activity, VisitRequest, Participation, Feedback, Notification

def seed_database(app):
    """Populate database with demonstration data."""
    with app.app_context():
        # Create instance folder if not exists
        os.makedirs(os.path.join(os.path.abspath(os.path.dirname(__file__)), 'instance'), exist_ok=True)
        
        # Create all tables
        db.create_all()

        # Check if already seeded
        if User.query.filter_by(email='admin@kindora.org').first():
            print("Database already contains data. Skipping seeding.")
            return

        print("Seeding database with demonstration data...")

        # 1. OLD AGE HOMES
        home1 = OldAgeHome(
            home_name="Sunshine Senior Care Home",
            address="42 Green Glen Layout, Bellandur, Bengaluru, Karnataka 560103",
            contact_person="Dr. Shalini Raman",
            contact_number="+91 98450 12345",
            email="sunshine@kindora.org",
            description="Established in 2012, Sunshine Senior Care Home provides holistic healthcare, emotional companionship, and community enrichment for 65 senior residents.",
            status="active",
            image_url="https://images.unsplash.com/photo-1581579438747-1dc8d17bbce4?auto=format&fit=crop&w=800&q=80",
            established_year=2012,
            capacity=65
        )

        home2 = OldAgeHome(
            home_name="Silver Linings Retirement & Wellness Haven",
            address="18 Harmony Valley Road, Whitefield, Bengaluru, Karnataka 560066",
            contact_person="Mr. Rajeshwar Rao",
            contact_number="+91 98450 67890",
            email="silvercare@kindora.org",
            description="Silver Linings is dedicated to joyful aging, peaceful garden walks, intellectual discourse, and therapeutic recreation for 50 beloved elderly citizens.",
            status="active",
            image_url="https://images.unsplash.com/photo-1576765608535-5f04d1e3f289?auto=format&fit=crop&w=800&q=80",
            established_year=2016,
            capacity=50
        )

        db.session.add_all([home1, home2])
        db.session.commit()

        # 2. USERS (Super Admin, 2 Home Admins, 10 Volunteers)
        super_admin = User(
            name="Kindora Super Admin",
            email="admin@kindora.org",
            phone="+91 90000 11111",
            role="portal_admin",
            interests="Portal Administration, Social Impact, Volunteer Community",
            account_status="active"
        )
        super_admin.set_password("admin123")

        home1_admin = User(
            name="Dr. Shalini Raman",
            email="sunshine@kindora.org",
            phone="+91 98450 12345",
            role="home_admin",
            interests="Elderly Healthcare, Art Therapy, Music Coordination",
            account_status="active",
            home_id=home1.id
        )
        home1_admin.set_password("admin123")

        home2_admin = User(
            name="Mr. Rajeshwar Rao",
            email="silvercare@kindora.org",
            phone="+91 98450 67890",
            role="home_admin",
            interests="Gardening, Yoga, Digital Inclusion for Seniors",
            account_status="active",
            home_id=home2.id
        )
        home2_admin.set_password("admin123")

        # Primary demo volunteer
        demo_volunteer = User(
            name="Aarav Sharma",
            email="volunteer@kindora.org",
            phone="+91 98765 43210",
            role="volunteer",
            interests="Reading & Storytelling, Digital Literacy, Music",
            account_status="active"
        )
        demo_volunteer.set_password("volunteer123")

        # 9 additional sample volunteers (total 10 volunteers)
        volunteer_data = [
            ("Priya Nair", "priya.nair@example.com", "+91 98765 11001", "Music & Singing, Indoor Games, Companionship"),
            ("Rahul Deshmukh", "rahul.d@example.com", "+91 98765 11002", "Gardening, Cultural Events, Reading"),
            ("Ananya Sengupta", "ananya.s@example.com", "+91 98765 11003", "Digital Literacy, Storytelling, Art"),
            ("Sneha Kulkarni", "sneha.k@example.com", "+91 98765 11004", "Indoor Games, Birthday Celebrations, Companionship"),
            ("Vikram Verma", "vikram.v@example.com", "+91 98765 11005", "Reading & Storytelling, Companionship Visits"),
            ("Rohit Bhatia", "rohit.b@example.com", "+91 98765 11006", "Music & Singing, Digital Literacy"),
            ("Meera Iyer", "meera.i@example.com", "+91 98765 11007", "Gardening, Cultural Events, Storytelling"),
            ("Arjun Patel", "arjun.p@example.com", "+91 98765 11008", "Birthday Celebrations, Indoor Games"),
            ("Kavita Menon", "kavita.m@example.com", "+91 98765 11009", "Companionship Visits, Reading & Storytelling")
        ]

        volunteers = [demo_volunteer]
        for name, email, phone, interests in volunteer_data:
            vol = User(
                name=name,
                email=email,
                phone=phone,
                role="volunteer",
                interests=interests,
                account_status="active"
            )
            vol.set_password("volunteer123")
            volunteers.append(vol)

        db.session.add_all([super_admin, home1_admin, home2_admin] + volunteers)
        db.session.commit()

        # 3. 8 SAMPLE ACTIVITIES
        today = datetime.now()
        act1_date = (today + timedelta(days=2)).strftime("%Y-%m-%d")
        act2_date = (today + timedelta(days=4)).strftime("%Y-%m-%d")
        act3_date = (today + timedelta(days=6)).strftime("%Y-%m-%d")
        act4_date = (today + timedelta(days=8)).strftime("%Y-%m-%d")
        act5_date = (today + timedelta(days=10)).strftime("%Y-%m-%d")
        act6_date = (today + timedelta(days=12)).strftime("%Y-%m-%d")
        act7_date = (today + timedelta(days=15)).strftime("%Y-%m-%d")
        act8_date = (today - timedelta(days=5)).strftime("%Y-%m-%d") # Past completed activity

        activities = [
            Activity(
                home_id=home1.id,
                activity_name="Golden Tales: Storytelling & Classic Literature Session",
                description="Spend a soulful morning sharing nostalgic stories, reading excerpts from classic Indian folklore, novels, and poetry with resident book lovers.",
                category="Reading & Storytelling",
                activity_date=act1_date,
                start_time="10:00 AM",
                end_time="12:00 PM",
                required_volunteers=4,
                available_slots=3,
                activity_image="https://images.unsplash.com/photo-1544717305-2782549b5136?auto=format&fit=crop&w=700&q=80",
                status="upcoming"
            ),
            Activity(
                home_id=home1.id,
                activity_name="Melodies & Memories: Acoustic Music & Bhajan Afternoon",
                description="Perform or sing along to timeless classics, old Bollywood tunes, folk songs, and devotional music. Instruments are warmly welcomed!",
                category="Music & Singing",
                activity_date=act2_date,
                start_time="03:00 PM",
                end_time="05:00 PM",
                required_volunteers=6,
                available_slots=4,
                activity_image="https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?auto=format&fit=crop&w=700&q=80",
                status="upcoming"
            ),
            Activity(
                home_id=home1.id,
                activity_name="Board Games, Carrom & Brain Puzzle Championship",
                description="Engage in friendly matches of Carrom, Chess, Scrabble, and jigsaw puzzles that spark laughter and keep cognitive faculties sharp.",
                category="Indoor Games",
                activity_date=act3_date,
                start_time="04:00 PM",
                end_time="06:00 PM",
                required_volunteers=5,
                available_slots=2,
                activity_image="https://images.unsplash.com/photo-1610890716171-6b1bb98ffd09?auto=format&fit=crop&w=700&q=80",
                status="upcoming"
            ),
            Activity(
                home_id=home2.id,
                activity_name="Green Thumbs Herbal & Flower Gardening Workshop",
                description="Help our senior residents repot blooming marigolds, care for indoor plants, nurture basil and mint beds, and enjoy the healing scent of fresh soil.",
                category="Gardening",
                activity_date=act4_date,
                start_time="08:30 AM",
                end_time="10:30 AM",
                required_volunteers=5,
                available_slots=4,
                activity_image="https://images.unsplash.com/photo-1416879595882-3373a0480b5b?auto=format&fit=crop&w=700&q=80",
                status="upcoming"
            ),
            Activity(
                home_id=home2.id,
                activity_name="Smartphone & Video Call Digital Literacy Workshop",
                description="Empower elders with 1-on-1 friendly guidance on using WhatsApp video calls to talk to grandchildren, YouTube music playlists, and safety settings.",
                category="Digital Literacy",
                activity_date=act5_date,
                start_time="11:00 AM",
                end_time="01:00 PM",
                required_volunteers=4,
                available_slots=2,
                activity_image="https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=700&q=80",
                status="upcoming"
            ),
            Activity(
                home_id=home1.id,
                activity_name="Grand November Birthday Gala & Sweet Feast",
                description="Celebrate the birthdays of our November resident stars with cake cutting, handmade greeting cards, festive decorations, and joyful dances.",
                category="Birthday Celebrations",
                activity_date=act6_date,
                start_time="04:30 PM",
                end_time="06:30 PM",
                required_volunteers=8,
                available_slots=6,
                activity_image="https://images.unsplash.com/photo-1464349095431-e9a21285b5f3?auto=format&fit=crop&w=700&q=80",
                status="upcoming"
            ),
            Activity(
                home_id=home2.id,
                activity_name="Traditional Folk Dance & Heritage Festival Evening",
                description="A colorful evening celebrating regional art, folk music, dance performances, and traditional storytelling followed by an artisanal dinner.",
                category="Cultural Events",
                activity_date=act7_date,
                start_time="05:00 PM",
                end_time="07:30 PM",
                required_volunteers=10,
                available_slots=7,
                activity_image="https://images.unsplash.com/photo-1533174072545-7a4b6ad7a6c3?auto=format&fit=crop&w=700&q=80",
                status="upcoming"
            ),
            Activity(
                home_id=home1.id,
                activity_name="Heart-to-Heart Gentle Walk & Tea Time Companionship",
                description="One-on-one companionship, gentle strolls across the shaded courtyard, sharing life lessons, and sharing afternoon herbal tea.",
                category="Companionship Visits",
                activity_date=act8_date,
                start_time="03:30 PM",
                end_time="05:30 PM",
                required_volunteers=6,
                available_slots=0,
                activity_image="https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?auto=format&fit=crop&w=700&q=80",
                status="completed"
            )
        ]

        db.session.add_all(activities)
        db.session.commit()

        # 4. SAMPLE VISIT REQUESTS (with various statuses: pending, approved, rejected, completed, cancelled)
        req_completed = VisitRequest(
            volunteer_id=demo_volunteer.id,
            home_id=home1.id,
            activity_id=activities[7].id,
            visit_date=act8_date,
            time_slot="Afternoon (03:30 PM - 05:30 PM)",
            number_of_volunteers=1,
            message="Looking forward to spending quality time with the resident elders and hearing their wonderful stories.",
            status="completed",
            created_at=today - timedelta(days=8)
        )

        req_approved1 = VisitRequest(
            volunteer_id=demo_volunteer.id,
            home_id=home1.id,
            activity_id=activities[0].id,
            visit_date=act1_date,
            time_slot="Morning (10:00 AM - 12:00 PM)",
            number_of_volunteers=1,
            message="Excited to bring a collection of inspirational short stories.",
            status="approved",
            created_at=today - timedelta(days=2)
        )

        req_pending1 = VisitRequest(
            volunteer_id=demo_volunteer.id,
            home_id=home2.id,
            activity_id=activities[4].id,
            visit_date=act5_date,
            time_slot="Morning (11:00 AM - 01:00 PM)",
            number_of_volunteers=1,
            message="I am proficient in mobile devices and can patiently help elders learn video calling.",
            status="pending",
            created_at=today - timedelta(days=1)
        )

        req_pending2 = VisitRequest(
            volunteer_id=volunteers[1].id, # Priya
            home_id=home1.id,
            activity_id=activities[1].id,
            visit_date=act2_date,
            time_slot="Afternoon (03:00 PM - 05:00 PM)",
            number_of_volunteers=2,
            message="I play the acoustic guitar and would love to perform evergreen classic songs.",
            status="pending",
            created_at=today - timedelta(days=1)
        )

        req_approved2 = VisitRequest(
            volunteer_id=volunteers[2].id, # Rahul
            home_id=home2.id,
            activity_id=activities[3].id,
            visit_date=act4_date,
            time_slot="Morning (08:30 AM - 10:30 AM)",
            number_of_volunteers=1,
            message="I love gardening and have experience cultivating organic herbs.",
            status="approved",
            created_at=today - timedelta(days=3)
        )

        req_rejected = VisitRequest(
            volunteer_id=volunteers[3].id, # Ananya
            home_id=home1.id,
            activity_id=activities[2].id,
            visit_date=act3_date,
            time_slot="Evening (04:00 PM - 06:00 PM)",
            number_of_volunteers=6,
            message="We are a group of 6 students who want to organize a tournament.",
            status="rejected",
            rejection_reason="Maximum allowable volunteer group capacity for this slot was already reached. Please choose another date or a smaller group.",
            created_at=today - timedelta(days=4)
        )

        req_cancelled = VisitRequest(
            volunteer_id=volunteers[4].id, # Sneha
            home_id=home1.id,
            activity_id=activities[5].id,
            visit_date=act6_date,
            time_slot="Evening (04:30 PM - 06:30 PM)",
            number_of_volunteers=1,
            message="Would love to participate.",
            status="cancelled",
            created_at=today - timedelta(days=5)
        )

        db.session.add_all([req_completed, req_approved1, req_pending1, req_pending2, req_approved2, req_rejected, req_cancelled])
        db.session.commit()

        # 5. SAMPLE PARTICIPATION RECORDS
        part1 = Participation(
            volunteer_id=demo_volunteer.id,
            activity_id=activities[7].id,
            visit_request_id=req_completed.id,
            hours_contributed=2.0,
            completion_date=act8_date,
            status="verified",
            notes="Aarav was exceptionally compassionate and engaged deeply with Mr. Sharma and Mrs. Rao during the tea walk."
        )

        # Add past participations for other volunteers to generate rich dashboard charts
        part2 = Participation(
            volunteer_id=volunteers[1].id, # Priya
            activity_id=activities[7].id,
            visit_request_id=None,
            hours_contributed=3.0,
            completion_date=(today - timedelta(days=12)).strftime("%Y-%m-%d"),
            status="verified",
            notes="Singing session delighted all residents."
        )

        part3 = Participation(
            volunteer_id=volunteers[2].id, # Rahul
            activity_id=activities[3].id,
            visit_request_id=None,
            hours_contributed=2.5,
            completion_date=(today - timedelta(days=18)).strftime("%Y-%m-%d"),
            status="verified",
            notes="Planted jasmine bushes in courtyard."
        )

        part4 = Participation(
            volunteer_id=volunteers[5].id, # Rohit
            activity_id=activities[1].id,
            visit_request_id=None,
            hours_contributed=4.0,
            completion_date=(today - timedelta(days=25)).strftime("%Y-%m-%d"),
            status="verified",
            notes="Music workshop conducted with high enthusiasm."
        )

        part5 = Participation(
            volunteer_id=volunteers[6].id, # Meera
            activity_id=activities[0].id,
            visit_request_id=None,
            hours_contributed=2.0,
            completion_date=(today - timedelta(days=32)).strftime("%Y-%m-%d"),
            status="verified",
            notes="Read short stories from Tagore."
        )

        db.session.add_all([part1, part2, part3, part4, part5])
        db.session.commit()

        # 6. SAMPLE FEEDBACK RECORDS
        fb1 = Feedback(
            volunteer_id=demo_volunteer.id,
            activity_id=activities[7].id,
            visit_request_id=req_completed.id,
            rating=5,
            comments="An unforgettable, heartfelt experience. Meeting the elders gave me so much peace and wisdom. The staff at Sunshine Senior Care were immensely supportive.",
            suggestions="Having a small designated sound system or microphone for quieter story sessions would be wonderful.",
            created_at=today - timedelta(days=4)
        )

        fb2 = Feedback(
            volunteer_id=volunteers[1].id,
            activity_id=activities[1].id,
            visit_request_id=None,
            rating=5,
            comments="Residents sang along with smiles that melted our hearts! We even danced together slowly.",
            suggestions="More song lyric printouts in large font would make it even easier for residents to join in.",
            created_at=today - timedelta(days=11)
        )

        fb3 = Feedback(
            volunteer_id=volunteers[2].id,
            activity_id=activities[3].id,
            visit_request_id=None,
            rating=4,
            comments="Gardening together was therapeutic. Mr. Deshpande shared secrets about rose grafting from 40 years ago!",
            suggestions="Provide garden aprons and smaller trowels suitable for frail hands.",
            created_at=today - timedelta(days=17)
        )

        db.session.add_all([fb1, fb2, fb3])

        # 7. NOTIFICATIONS
        notif1 = Notification(
            user_id=demo_volunteer.id,
            title="Visit Request Approved!",
            message="Your visit request for 'Golden Tales: Storytelling' on " + act1_date + " has been approved by Sunshine Senior Care Home.",
            is_read=False,
            created_at=today - timedelta(hours=5)
        )
        notif2 = Notification(
            user_id=demo_volunteer.id,
            title="Visit Completed & Hours Verified",
            message="Thank you for your visit on " + act8_date + "! 2.0 hours have been added to your profile. Please leave your feedback.",
            is_read=True,
            created_at=today - timedelta(days=4)
        )
        db.session.add_all([notif1, notif2])

        db.session.commit()
        print("Database seeded successfully with all sample records!")

if __name__ == '__main__':
    from flask import Flask
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    seed_database(app)
