from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    """User account model for Volunteers, Home Admins, and Portal Admin."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='volunteer') # 'volunteer', 'home_admin', 'portal_admin'
    interests = db.Column(db.String(255), nullable=True) # e.g. "Reading, Gardening, Music"
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    account_status = db.Column(db.String(20), default='active') # 'active', 'inactive'

    # Optional association with an old age home (if role == 'home_admin')
    home_id = db.Column(db.Integer, db.ForeignKey('old_age_homes.id'), nullable=True)

    # Relationships
    visit_requests = db.relationship('VisitRequest', backref='volunteer', lazy=True, foreign_keys='VisitRequest.volunteer_id')
    participations = db.relationship('Participation', backref='volunteer', lazy=True)
    feedbacks = db.relationship('Feedback', backref='volunteer', lazy=True)
    notifications = db.relationship('Notification', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def total_hours(self):
        """Calculate total verified volunteer hours."""
        return sum(p.hours_contributed for p in self.participations if p.status in ['attended', 'verified'])

    @property
    def completed_visits_count(self):
        """Count completed visits."""
        return len([p for p in self.participations if p.status in ['attended', 'verified']])

    def __repr__(self):
        return f"<User {self.email} ({self.role})>"


class OldAgeHome(db.Model):
    """Old Age Home registered in the portal."""
    __tablename__ = 'old_age_homes'

    id = db.Column(db.Integer, primary_key=True)
    home_name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.Text, nullable=False)
    contact_person = db.Column(db.String(120), nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='active') # 'active', 'inactive'
    image_url = db.Column(db.String(255), nullable=True)
    established_year = db.Column(db.Integer, nullable=True)
    capacity = db.Column(db.Integer, default=50)

    # Relationships
    activities = db.relationship('Activity', backref='home', lazy=True, cascade='all, delete-orphan')
    visit_requests = db.relationship('VisitRequest', backref='home', lazy=True)
    admins = db.relationship('User', backref='managed_home', lazy=True)

    def __repr__(self):
        return f"<OldAgeHome {self.home_name}>"


class Activity(db.Model):
    """Activity organized at an Old Age Home."""
    __tablename__ = 'activities'

    id = db.Column(db.Integer, primary_key=True)
    home_id = db.Column(db.Integer, db.ForeignKey('old_age_homes.id'), nullable=False)
    activity_name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(80), nullable=False) 
    # Categories: 'Reading & Storytelling', 'Music & Singing', 'Indoor Games', 'Gardening',
    # 'Digital Literacy', 'Birthday Celebrations', 'Cultural Events', 'Companionship Visits'
    activity_date = db.Column(db.String(20), nullable=False) # Format: YYYY-MM-DD
    start_time = db.Column(db.String(20), nullable=False)   # e.g. "10:00 AM"
    end_time = db.Column(db.String(20), nullable=False)     # e.g. "12:00 PM"
    required_volunteers = db.Column(db.Integer, default=5)
    available_slots = db.Column(db.Integer, default=5)
    activity_image = db.Column(db.String(255), nullable=True)
    status = db.Column(db.String(20), default='upcoming') # 'upcoming', 'ongoing', 'completed', 'cancelled'

    # Relationships
    visit_requests = db.relationship('VisitRequest', backref='activity', lazy=True)
    participations = db.relationship('Participation', backref='activity', lazy=True)
    feedbacks = db.relationship('Feedback', backref='activity', lazy=True)

    def __repr__(self):
        return f"<Activity {self.activity_name} ({self.category})>"


class VisitRequest(db.Model):
    """Volunteer visit booking request."""
    __tablename__ = 'visit_requests'

    id = db.Column(db.Integer, primary_key=True)
    volunteer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    home_id = db.Column(db.Integer, db.ForeignKey('old_age_homes.id'), nullable=False)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id'), nullable=True)
    visit_date = db.Column(db.String(20), nullable=False) # YYYY-MM-DD
    time_slot = db.Column(db.String(60), nullable=False)  # e.g. "Morning (10:00 AM - 12:00 PM)"
    number_of_volunteers = db.Column(db.Integer, default=1)
    message = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='pending') # 'pending', 'approved', 'rejected', 'completed', 'cancelled'
    rejection_reason = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    participation = db.relationship('Participation', backref='visit_request', uselist=False, lazy=True)
    feedback = db.relationship('Feedback', backref='visit_request', uselist=False, lazy=True)

    def __repr__(self):
        return f"<VisitRequest id={self.id} status={self.status}>"


class Participation(db.Model):
    """Participation record confirming volunteer visit completion and hours."""
    __tablename__ = 'participation'

    id = db.Column(db.Integer, primary_key=True)
    volunteer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id'), nullable=True)
    visit_request_id = db.Column(db.Integer, db.ForeignKey('visit_requests.id'), nullable=True)
    hours_contributed = db.Column(db.Float, default=2.0)
    completion_date = db.Column(db.String(20), nullable=False) # YYYY-MM-DD
    status = db.Column(db.String(20), default='attended') # 'attended', 'absent', 'verified'
    notes = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f"<Participation vol={self.volunteer_id} hours={self.hours_contributed}>"


class Feedback(db.Model):
    """Volunteer feedback submitted after completed visit."""
    __tablename__ = 'feedback'

    id = db.Column(db.Integer, primary_key=True)
    volunteer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    activity_id = db.Column(db.Integer, db.ForeignKey('activities.id'), nullable=True)
    visit_request_id = db.Column(db.Integer, db.ForeignKey('visit_requests.id'), nullable=True)
    rating = db.Column(db.Integer, nullable=False) # 1 to 5
    comments = db.Column(db.Text, nullable=False)
    suggestions = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Feedback rating={self.rating}>"


class Notification(db.Model):
    """Internal user notifications for booking approvals, reminders, etc."""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Notification user={self.user_id} read={self.is_read}>"


class ContactMessage(db.Model):
    """Messages submitted via public contact form."""
    __tablename__ = 'contact_messages'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<ContactMessage from={self.email}>"
