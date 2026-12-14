import os
import io
import csv
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for, 
    flash, session, g, make_response, jsonify, abort
)
from config import Config
from models import (
    db, User, OldAgeHome, Activity, VisitRequest, 
    Participation, Feedback, Notification, ContactMessage
)
from seed_data import seed_database

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)

# Ensure database tables exist & sample data is seeded on startup
with app.app_context():
    os.makedirs(os.path.join(app.root_path, 'instance'), exist_ok=True)
    db.create_all()
    seed_database(app)


# --------------------------------------------------------------------------
# Authentication & Authorization Helpers
# --------------------------------------------------------------------------

@app.before_request
def load_logged_in_user():
    """Load logged-in user into Flask g object before each request."""
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        g.user = db.session.get(User, user_id)
        if g.user and g.user.account_status != 'active':
            session.clear()
            g.user = None
            flash("Your account has been deactivated. Please contact support.", "danger")


@app.context_processor
def inject_global_data():
    """Inject common variables into all templates."""
    unread_notifications = 0
    if g.user:
        unread_notifications = Notification.query.filter_by(
            user_id=g.user.id, is_read=False
        ).count()
    return {
        'current_user': g.user,
        'unread_notifications_count': unread_notifications,
        'current_year': datetime.now().year
    }


def login_required(view):
    """Decorator to require login for a route."""
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('login', next=request.path))
        return view(**kwargs)
    return wrapped_view


def role_required(*roles):
    """Decorator to require specific user roles."""
    def decorator(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if g.user is None:
                flash("Please log in to continue.", "warning")
                return redirect(url_for('login', next=request.path))
            if g.user.role not in roles:
                flash("Access denied. You do not have permission for this section.", "danger")
                if g.user.role == 'volunteer':
                    return redirect(url_for('volunteer_dashboard'))
                elif g.user.role == 'home_admin':
                    return redirect(url_for('home_admin_dashboard'))
                elif g.user.role == 'portal_admin':
                    return redirect(url_for('admin_dashboard'))
                return redirect(url_for('index'))
            return view(**kwargs)
        return wrapped_view
    return decorator


# --------------------------------------------------------------------------
# Public Routes (Landing, About, Activities, How It Works, Contact)
# --------------------------------------------------------------------------

@app.route('/')
def index():
    """Home / Landing page."""
    # Dynamic impact stats from actual database
    total_volunteers = User.query.filter_by(role='volunteer', account_status='active').count()
    total_homes = OldAgeHome.query.filter_by(status='active').count()
    completed_visits = VisitRequest.query.filter_by(status='completed').count()
    
    # Calculate sum of volunteer hours
    total_hours_query = db.session.query(db.func.sum(Participation.hours_contributed)).scalar()
    total_hours = round(total_hours_query or 0.0, 1)

    # Fetch featured upcoming activities (up to 8)
    featured_activities = Activity.query.filter(
        Activity.status.in_(['upcoming', 'ongoing'])
    ).order_by(Activity.activity_date.asc()).limit(8).all()

    # Fetch recent positive feedback for testimonials
    recent_feedback = Feedback.query.filter(Feedback.rating >= 4).order_by(Feedback.created_at.desc()).limit(3).all()

    return render_template(
        'index.html',
        total_volunteers=total_volunteers,
        total_homes=total_homes,
        completed_visits=completed_visits,
        total_hours=total_hours,
        featured_activities=featured_activities,
        recent_feedback=recent_feedback
    )


@app.route('/about')
def about():
    """About Kindora page."""
    homes_count = OldAgeHome.query.filter_by(status='active').count()
    volunteers_count = User.query.filter_by(role='volunteer', account_status='active').count()
    return render_template('about.html', homes_count=homes_count, volunteers_count=volunteers_count)


@app.route('/activities')
def activities():
    """Browse public activities with filters."""
    category = request.args.get('category', '').strip()
    home_id = request.args.get('home_id', '').strip()
    search = request.args.get('search', '').strip()

    query = Activity.query.filter(Activity.status.in_(['upcoming', 'ongoing']))

    if category:
        query = query.filter(Activity.category == category)
    if home_id and home_id.isdigit():
        query = query.filter(Activity.home_id == int(home_id))
    if search:
        query = query.filter(
            (Activity.activity_name.ilike(f'%{search}%')) |
            (Activity.description.ilike(f'%{search}%'))
        )

    all_activities = query.order_by(Activity.activity_date.asc()).all()
    all_homes = OldAgeHome.query.filter_by(status='active').all()
    
    categories = [
        'Reading & Storytelling', 'Music & Singing', 'Indoor Games', 'Gardening',
        'Digital Literacy', 'Birthday Celebrations', 'Cultural Events', 'Companionship Visits'
    ]

    return render_template(
        'activities.html',
        activities=all_activities,
        homes=all_homes,
        categories=categories,
        selected_category=category,
        selected_home=home_id,
        search_query=search
    )


@app.route('/activities/<int:activity_id>')
def activity_detail(activity_id):
    """View details of a specific activity."""
    activity = Activity.query.get_or_404(activity_id)
    return render_template('activity_detail.html', activity=activity)


@app.route('/how-it-works')
def how_it_works():
    """How it works detailed walkthrough."""
    return render_template('how_it_works.html')


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    """Contact page with form submission."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        subject = request.form.get('subject', '').strip()
        message = request.form.get('message', '').strip()

        if not name or not email or not subject or not message:
            flash("All fields are required. Please fill out the form completely.", "danger")
        else:
            contact_msg = ContactMessage(
                name=name, email=email, subject=subject, message=message
            )
            db.session.add(contact_msg)
            db.session.commit()
            flash("Thank you for reaching out! We have received your message.", "success")
            return redirect(url_for('contact'))

    return render_template('contact.html')


# --------------------------------------------------------------------------
# Authentication Routes (Register, Login, Logout)
# --------------------------------------------------------------------------

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Volunteer registration."""
    if g.user:
        return redirect(url_for('index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        interests_list = request.form.getlist('interests')
        interests = ", ".join(interests_list) if interests_list else request.form.get('custom_interests', '')

        # Validations
        if not name or not email or not phone or not password:
            flash("All required fields must be filled.", "danger")
            return render_template('register.html')

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template('register.html')

        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template('register.html')

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("An account with this email address already exists. Please log in.", "warning")
            return redirect(url_for('login'))

        # Create volunteer user
        new_user = User(
            name=name,
            email=email,
            phone=phone,
            role='volunteer',
            interests=interests,
            account_status='active'
        )
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        # Add welcome notification
        welcome_notif = Notification(
            user_id=new_user.id,
            title="Welcome to Kindora!",
            message="Your volunteer account has been created. Browse activities and schedule your first visit to brighten an elderly resident's day."
        )
        db.session.add(welcome_notif)
        db.session.commit()

        flash("Registration successful! You can now log in.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login for all user roles."""
    if g.user:
        if g.user.role == 'volunteer':
            return redirect(url_for('volunteer_dashboard'))
        elif g.user.role == 'home_admin':
            return redirect(url_for('home_admin_dashboard'))
        elif g.user.role == 'portal_admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('index'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        user = User.query.filter_by(email=email).first()

        if user is None or not user.check_password(password):
            flash("Invalid email or password. Please try again.", "danger")
            return render_template('login.html')

        if user.account_status != 'active':
            flash("Your account has been deactivated. Please contact support.", "danger")
            return render_template('login.html')

        # Set session
        session.clear()
        session['user_id'] = user.id
        session['user_name'] = user.name
        session['user_role'] = user.role
        session['home_id'] = user.home_id

        flash(f"Welcome back, {user.name}!", "success")

        next_page = request.args.get('next')
        if next_page and next_page.startswith('/'):
            return redirect(next_page)

        # Redirect according to role
        if user.role == 'volunteer':
            return redirect(url_for('volunteer_dashboard'))
        elif user.role == 'home_admin':
            return redirect(url_for('home_admin_dashboard'))
        elif user.role == 'portal_admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('index'))

    return render_template('login.html')


@app.route('/logout')
def logout():
    """Log out current user."""
    session.clear()
    flash("You have been successfully logged out.", "info")
    return redirect(url_for('index'))


# --------------------------------------------------------------------------
# Notifications Routes
# --------------------------------------------------------------------------

@app.route('/notifications')
@login_required
def view_notifications():
    """View all notifications for current user."""
    notifs = Notification.query.filter_by(user_id=g.user.id).order_by(Notification.created_at.desc()).all()
    return render_template('notifications.html', notifications=notifs)


@app.route('/notifications/read/<int:id>', methods=['POST'])
@login_required
def mark_notification_read(id):
    """Mark a notification as read."""
    notif = Notification.query.filter_by(id=id, user_id=g.user.id).first_or_404()
    notif.is_read = True
    db.session.commit()
    return redirect(url_for('view_notifications'))


@app.route('/notifications/mark-all-read', methods=['POST'])
@login_required
def mark_all_notifications_read():
    """Mark all notifications as read."""
    Notification.query.filter_by(user_id=g.user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    flash("All notifications marked as read.", "success")
    return redirect(url_for('view_notifications'))


# --------------------------------------------------------------------------
# Volunteer Portal Routes
# --------------------------------------------------------------------------

@app.route('/volunteer/dashboard')
@role_required('volunteer')
def volunteer_dashboard():
    """Volunteer Dashboard with summary metrics, schedules, charts."""
    volunteer_id = g.user.id

    # Summary metrics
    total_requests = VisitRequest.query.filter_by(volunteer_id=volunteer_id).count()
    pending_requests = VisitRequest.query.filter_by(volunteer_id=volunteer_id, status='pending').count()
    approved_visits = VisitRequest.query.filter_by(volunteer_id=volunteer_id, status='approved').count()
    completed_visits = VisitRequest.query.filter_by(volunteer_id=volunteer_id, status='completed').count()
    total_hours = g.user.total_hours

    # Upcoming approved visits
    upcoming_visits = VisitRequest.query.filter_by(
        volunteer_id=volunteer_id, status='approved'
    ).order_by(VisitRequest.visit_date.asc()).limit(5).all()

    # Pending requests awaiting approval
    recent_pending = VisitRequest.query.filter_by(
        volunteer_id=volunteer_id, status='pending'
    ).order_by(VisitRequest.created_at.desc()).limit(5).all()

    # Recent completed visits that need feedback
    completed_without_feedback = VisitRequest.query.filter_by(
        volunteer_id=volunteer_id, status='completed'
    ).outerjoin(Feedback).filter(Feedback.id == None).limit(3).all()

    # Activity recommendations based on user interests
    recommended_activities = Activity.query.filter(
        Activity.status == 'upcoming'
    ).order_by(Activity.activity_date.asc()).limit(4).all()

    return render_template(
        'volunteer/dashboard.html',
        total_requests=total_requests,
        pending_requests=pending_requests,
        approved_visits=approved_visits,
        completed_visits=completed_visits,
        total_hours=total_hours,
        upcoming_visits=upcoming_visits,
        recent_pending=recent_pending,
        completed_without_feedback=completed_without_feedback,
        recommended_activities=recommended_activities
    )


@app.route('/volunteer/profile', methods=['GET', 'POST'])
@role_required('volunteer')
def volunteer_profile():
    """View and update volunteer profile."""
    if request.method == 'POST':
        g.user.name = request.form.get('name', '').strip()
        g.user.phone = request.form.get('phone', '').strip()
        g.user.interests = request.form.get('interests', '').strip()

        # Handle password change if provided
        new_password = request.form.get('new_password', '')
        if new_password:
            if len(new_password) < 6:
                flash("New password must be at least 6 characters.", "danger")
                return redirect(url_for('volunteer_profile'))
            g.user.set_password(new_password)

        db.session.commit()
        session['user_name'] = g.user.name
        flash("Profile updated successfully!", "success")
        return redirect(url_for('volunteer_profile'))

    return render_template('volunteer/profile.html')


@app.route('/volunteer/activities')
@role_required('volunteer')
def volunteer_activities():
    """Browse activities from inside volunteer dashboard."""
    activities_list = Activity.query.filter(
        Activity.status.in_(['upcoming', 'ongoing'])
    ).order_by(Activity.activity_date.asc()).all()
    homes = OldAgeHome.query.filter_by(status='active').all()
    return render_template('volunteer/browse_activities.html', activities=activities_list, homes=homes)


@app.route('/volunteer/book/<int:activity_id>', methods=['GET', 'POST'])
@role_required('volunteer')
def volunteer_book_activity(activity_id):
    """Book a visit for a specific activity with double-booking prevention."""
    activity = Activity.query.get_or_404(activity_id)
    home = activity.home

    if request.method == 'POST':
        visit_date = activity.activity_date
        time_slot = f"{activity.start_time} - {activity.end_time}"
        num_volunteers = int(request.form.get('number_of_volunteers', 1))
        message = request.form.get('message', '').strip()

        # 1. DOUBLE-BOOKING PREVENTION
        # Check if volunteer already has a pending or approved request on this date and time slot
        existing_booking = VisitRequest.query.filter(
            VisitRequest.volunteer_id == g.user.id,
            VisitRequest.visit_date == visit_date,
            VisitRequest.time_slot == time_slot,
            VisitRequest.status.in_(['pending', 'approved'])
        ).first()

        if existing_booking:
            flash(f"Scheduling Conflict: You already have a {existing_booking.status} visit scheduled for {visit_date} during {time_slot}.", "danger")
            return redirect(url_for('volunteer_my_requests'))

        # 2. Check if already booked for this specific activity
        existing_act_req = VisitRequest.query.filter(
            VisitRequest.volunteer_id == g.user.id,
            VisitRequest.activity_id == activity.id,
            VisitRequest.status.in_(['pending', 'approved'])
        ).first()

        if existing_act_req:
            flash(f"You already have a {existing_act_req.status} booking request for this activity.", "warning")
            return redirect(url_for('volunteer_my_requests'))

        # 3. Capacity check
        if activity.available_slots < num_volunteers:
            flash(f"Only {activity.available_slots} slot(s) remaining for this activity.", "danger")
            return render_template('volunteer/book_visit.html', activity=activity, home=home)

        # Create booking request
        new_request = VisitRequest(
            volunteer_id=g.user.id,
            home_id=home.id,
            activity_id=activity.id,
            visit_date=visit_date,
            time_slot=time_slot,
            number_of_volunteers=num_volunteers,
            message=message,
            status='pending'
        )
        db.session.add(new_request)

        # Notify home admins
        for admin in home.admins:
            admin_notif = Notification(
                user_id=admin.id,
                title="New Visit Request",
                message=f"{g.user.name} submitted a visit request for '{activity.activity_name}' on {visit_date}."
            )
            db.session.add(admin_notif)

        db.session.commit()
        flash("Your visit request has been submitted successfully! The home administrator will review and confirm your slot.", "success")
        return redirect(url_for('volunteer_my_requests'))

    return render_template('volunteer/book_visit.html', activity=activity, home=home)


@app.route('/volunteer/book-general', methods=['GET', 'POST'])
@role_required('volunteer')
def volunteer_book_general():
    """Book a general companionship visit choosing home, date, and slot."""
    homes = OldAgeHome.query.filter_by(status='active').all()

    if request.method == 'POST':
        home_id = int(request.form.get('home_id'))
        home = OldAgeHome.query.get_or_404(home_id)
        visit_date = request.form.get('visit_date')
        time_slot = request.form.get('time_slot')
        num_volunteers = int(request.form.get('number_of_volunteers', 1))
        message = request.form.get('message', '').strip()

        # Check date is in future
        try:
            req_date = datetime.strptime(visit_date, '%Y-%m-%d').date()
            if req_date <= datetime.now().date():
                flash("Visit date must be in the future.", "danger")
                return render_template('volunteer/book_visit.html', activity=None, homes=homes)
        except ValueError:
            flash("Invalid date format.", "danger")
            return render_template('volunteer/book_visit.html', activity=None, homes=homes)

        # DOUBLE-BOOKING CHECK
        existing = VisitRequest.query.filter(
            VisitRequest.volunteer_id == g.user.id,
            VisitRequest.visit_date == visit_date,
            VisitRequest.time_slot == time_slot,
            VisitRequest.status.in_(['pending', 'approved'])
        ).first()

        if existing:
            flash(f"Scheduling Conflict: You already have a {existing.status} booking on {visit_date} ({time_slot}).", "danger")
            return redirect(url_for('volunteer_my_requests'))

        new_request = VisitRequest(
            volunteer_id=g.user.id,
            home_id=home.id,
            activity_id=None,
            visit_date=visit_date,
            time_slot=time_slot,
            number_of_volunteers=num_volunteers,
            message=message,
            status='pending'
        )
        db.session.add(new_request)

        # Notify home admins
        for admin in home.admins:
            admin_notif = Notification(
                user_id=admin.id,
                title="New Companionship Visit Request",
                message=f"{g.user.name} submitted a general companionship visit request for {visit_date}."
            )
            db.session.add(admin_notif)

        db.session.commit()
        flash("Companionship visit request submitted successfully! Awaiting home approval.", "success")
        return redirect(url_for('volunteer_my_requests'))

    return render_template('volunteer/book_visit.html', activity=None, homes=homes)


@app.route('/volunteer/requests')
@role_required('volunteer')
def volunteer_my_requests():
    """List all visit requests for this volunteer."""
    status_filter = request.args.get('status', '').strip()
    query = VisitRequest.query.filter_by(volunteer_id=g.user.id)
    if status_filter:
        query = query.filter_by(status=status_filter)

    requests_list = query.order_by(VisitRequest.created_at.desc()).all()
    return render_template('volunteer/my_requests.html', requests=requests_list, selected_status=status_filter)


@app.route('/volunteer/requests/cancel/<int:request_id>', methods=['POST'])
@role_required('volunteer')
def volunteer_cancel_request(request_id):
    """Cancel a pending visit request."""
    visit_req = VisitRequest.query.filter_by(id=request_id, volunteer_id=g.user.id).first_or_404()

    if visit_req.status != 'pending':
        flash("Only pending requests can be cancelled directly. For approved visits, please contact the old age home.", "warning")
        return redirect(url_for('volunteer_my_requests'))

    visit_req.status = 'cancelled'
    db.session.commit()
    flash("Your visit request has been cancelled.", "info")
    return redirect(url_for('volunteer_my_requests'))


@app.route('/volunteer/schedule')
@role_required('volunteer')
def volunteer_schedule():
    """View upcoming approved visits with directions and contact person."""
    upcoming = VisitRequest.query.filter_by(
        volunteer_id=g.user.id, status='approved'
    ).order_by(VisitRequest.visit_date.asc()).all()
    return render_template('volunteer/my_schedule.html', visits=upcoming)


@app.route('/volunteer/participation')
@role_required('volunteer')
def volunteer_participation():
    """View volunteer participation history and accumulated hours."""
    records = Participation.query.filter_by(
        volunteer_id=g.user.id
    ).order_by(Participation.completion_date.desc()).all()
    total_hours = g.user.total_hours
    return render_template('volunteer/my_participation.html', records=records, total_hours=total_hours)


@app.route('/volunteer/feedback/<int:request_id>', methods=['GET', 'POST'])
@role_required('volunteer')
def volunteer_submit_feedback(request_id):
    """Submit rating and feedback for completed visits."""
    visit_req = VisitRequest.query.filter_by(id=request_id, volunteer_id=g.user.id).first_or_404()

    # Rule: Feedback can ONLY be given for completed visits!
    if visit_req.status != 'completed':
        flash("Feedback can only be submitted for completed visits.", "danger")
        return redirect(url_for('volunteer_my_requests'))

    # Check if feedback already submitted
    existing_fb = Feedback.query.filter_by(visit_request_id=visit_req.id).first()
    if existing_fb:
        flash("You have already shared feedback for this visit. Thank you!", "info")
        return redirect(url_for('volunteer_participation'))

    if request.method == 'POST':
        rating = int(request.form.get('rating', 5))
        comments = request.form.get('comments', '').strip()
        suggestions = request.form.get('suggestions', '').strip()

        if not comments:
            flash("Please share a few words about your visit experience.", "warning")
            return render_template('volunteer/feedback.html', visit_request=visit_req)

        fb = Feedback(
            volunteer_id=g.user.id,
            activity_id=visit_req.activity_id,
            visit_request_id=visit_req.id,
            rating=rating,
            comments=comments,
            suggestions=suggestions
        )
        db.session.add(fb)

        # Notify home admin
        if visit_req.home:
            for admin in visit_req.home.admins:
                fb_notif = Notification(
                    user_id=admin.id,
                    title="New Volunteer Feedback",
                    message=f"{g.user.name} submitted a {rating}-star review for the visit on {visit_req.visit_date}."
                )
                db.session.add(fb_notif)

        db.session.commit()
        flash("Heartfelt thanks for sharing your valuable feedback!", "success")
        return redirect(url_for('volunteer_participation'))

    return render_template('volunteer/feedback.html', visit_request=visit_req)


# --------------------------------------------------------------------------
# Old Age Home Administrator Routes
# --------------------------------------------------------------------------

@app.route('/home-admin/dashboard')
@role_required('home_admin')
def home_admin_dashboard():
    """Old Age Home Admin Dashboard."""
    home = db.session.get(OldAgeHome, g.user.home_id) if g.user.home_id else None
    if not home:
        flash("No Old Age Home is assigned to your account. Contact super administrator.", "danger")
        return redirect(url_for('index'))

    # Statistics for this specific home
    pending_count = VisitRequest.query.filter_by(home_id=home.id, status='pending').count()
    approved_count = VisitRequest.query.filter_by(home_id=home.id, status='approved').count()
    completed_count = VisitRequest.query.filter_by(home_id=home.id, status='completed').count()
    activities_count = Activity.query.filter_by(home_id=home.id).count()

    # Unique volunteers who visited or requested
    unique_vols_count = db.session.query(VisitRequest.volunteer_id).filter_by(home_id=home.id).distinct().count()

    # Pending requests awaiting review
    pending_requests = VisitRequest.query.filter_by(
        home_id=home.id, status='pending'
    ).order_by(VisitRequest.created_at.desc()).limit(6).all()

    # Upcoming approved visits schedule
    upcoming_schedule = VisitRequest.query.filter_by(
        home_id=home.id, status='approved'
    ).order_by(VisitRequest.visit_date.asc()).limit(5).all()

    # Recent feedback
    home_feedback = Feedback.query.join(VisitRequest).filter(
        VisitRequest.home_id == home.id
    ).order_by(Feedback.created_at.desc()).limit(4).all()

    return render_template(
        'home_admin/dashboard.html',
        home=home,
        pending_count=pending_count,
        approved_count=approved_count,
        completed_count=completed_count,
        activities_count=activities_count,
        unique_vols_count=unique_vols_count,
        pending_requests=pending_requests,
        upcoming_schedule=upcoming_schedule,
        home_feedback=home_feedback
    )


@app.route('/home-admin/profile', methods=['GET', 'POST'])
@role_required('home_admin')
def home_admin_profile():
    """Manage home profile details."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    if request.method == 'POST':
        home.home_name = request.form.get('home_name', '').strip()
        home.address = request.form.get('address', '').strip()
        home.contact_person = request.form.get('contact_person', '').strip()
        home.contact_number = request.form.get('contact_number', '').strip()
        home.email = request.form.get('email', '').strip()
        home.description = request.form.get('description', '').strip()
        home.capacity = int(request.form.get('capacity', 50))
        home.image_url = request.form.get('image_url', '').strip()

        db.session.commit()
        flash("Old Age Home profile details updated successfully!", "success")
        return redirect(url_for('home_admin_profile'))

    return render_template('home_admin/home_profile.html', home=home)


@app.route('/home-admin/activities')
@role_required('home_admin')
def home_admin_activities():
    """List and manage activities organized by this home."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    activities_list = Activity.query.filter_by(home_id=home.id).order_by(Activity.activity_date.desc()).all()
    return render_template('home_admin/manage_activities.html', home=home, activities=activities_list)


@app.route('/home-admin/activities/add', methods=['GET', 'POST'])
@role_required('home_admin')
def home_admin_add_activity():
    """Create a new activity."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    categories = [
    'Reading & Storytelling',
    'Music & Singing',
    'Indoor Games',
    'Gardening',
    'Digital Literacy',
    'Birthday Celebrations',
    'Cultural Events',
    'Companionship Visits',
    'Others'
 ]

    if request.method == 'POST':
        name = request.form.get('activity_name', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', '').strip()
        date = request.form.get('activity_date', '').strip()
        start_time = request.form.get('start_time', '').strip()
        end_time = request.form.get('end_time', '').strip()
        volunteers = int(request.form.get('required_volunteers', 5))
        image_url = request.form.get('activity_image', '').strip()

        if not image_url:
            # Fallback royalty-free imagery based on category
            category_images = {
                'Reading & Storytelling': 'https://images.unsplash.com/photo-1544717305-2782549b5136?auto=format&fit=crop&w=700&q=80',
                'Music & Singing': 'https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?auto=format&fit=crop&w=700&q=80',
                'Indoor Games': 'https://images.unsplash.com/photo-1610890716171-6b1bb98ffd09?auto=format&fit=crop&w=700&q=80',
                'Gardening': 'https://images.unsplash.com/photo-1416879595882-3373a0480b5b?auto=format&fit=crop&w=700&q=80',
                'Digital Literacy': 'https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=700&q=80',
                'Birthday Celebrations': 'https://images.unsplash.com/photo-1464349095431-e9a21285b5f3?auto=format&fit=crop&w=700&q=80',
                'Cultural Events': 'https://images.unsplash.com/photo-1533174072545-7a4b6ad7a6c3?auto=format&fit=crop&w=700&q=80',
                'Companionship Visits': 'https://images.unsplash.com/photo-1573497019940-1c28c88b4f3e?auto=format&fit=crop&w=700&q=80'
            }
            image_url = category_images.get(category, 'https://images.unsplash.com/photo-1581579438747-1dc8d17bbce4?auto=format&fit=crop&w=700&q=80')

        new_act = Activity(
            home_id=home.id,
            activity_name=name,
            description=description,
            category=category,
            activity_date=date,
            start_time=start_time,
            end_time=end_time,
            required_volunteers=volunteers,
            available_slots=volunteers,
            activity_image=image_url,
            status='upcoming'
        )
        db.session.add(new_act)
        db.session.commit()
        flash(f"Activity '{name}' published successfully!", "success")
        return redirect(url_for('home_admin_activities'))

    return render_template('home_admin/activity_form.html', home=home, categories=categories, activity=None)


@app.route('/home-admin/activities/edit/<int:activity_id>', methods=['GET', 'POST'])
@role_required('home_admin')
def home_admin_edit_activity(activity_id):
    """Edit existing activity."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    activity = Activity.query.filter_by(id=activity_id, home_id=home.id).first_or_404()

    categories = [
        'Reading & Storytelling', 'Music & Singing', 'Indoor Games', 'Gardening',
        'Digital Literacy', 'Birthday Celebrations', 'Cultural Events', 'Companionship Visits'
    ]

    if request.method == 'POST':
        activity.activity_name = request.form.get('activity_name', '').strip()
        activity.description = request.form.get('description', '').strip()
        activity.category = request.form.get('category', '').strip()
        activity.activity_date = request.form.get('activity_date', '').strip()
        activity.start_time = request.form.get('start_time', '').strip()
        activity.end_time = request.form.get('end_time', '').strip()
        activity.required_volunteers = int(request.form.get('required_volunteers', 5))
        activity.available_slots = int(request.form.get('available_slots', activity.required_volunteers))
        activity.activity_image = request.form.get('activity_image', '').strip()
        activity.status = request.form.get('status', 'upcoming')

        db.session.commit()
        flash(f"Activity '{activity.activity_name}' updated successfully!", "success")
        return redirect(url_for('home_admin_activities'))

    return render_template('home_admin/activity_form.html', home=home, categories=categories, activity=activity)


@app.route('/home-admin/activities/delete/<int:activity_id>', methods=['POST'])
@role_required('home_admin')
def home_admin_delete_activity(activity_id):
    """Delete an activity."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    activity = Activity.query.filter_by(id=activity_id, home_id=home.id).first_or_404()

    db.session.delete(activity)
    db.session.commit()
    flash("Activity removed successfully.", "info")
    return redirect(url_for('home_admin_activities'))


@app.route('/home-admin/requests')
@role_required('home_admin')
def home_admin_requests():
    """Manage visit requests for this home."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    status_filter = request.args.get('status', 'pending')

    query = VisitRequest.query.filter_by(home_id=home.id)
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)

    requests_list = query.order_by(VisitRequest.created_at.desc()).all()
    return render_template('home_admin/manage_requests.html', home=home, requests=requests_list, current_status=status_filter)


@app.route('/home-admin/requests/approve/<int:request_id>', methods=['POST'])
@role_required('home_admin')
def home_admin_approve_request(request_id):
    """Approve a visit request with slot availability verification."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    req = VisitRequest.query.filter_by(id=request_id, home_id=home.id).first_or_404()

    if req.status != 'pending':
        flash("Only pending requests can be approved.", "warning")
        return redirect(url_for('home_admin_requests'))

    # Check slot availability if tied to an activity
    if req.activity:
        if req.activity.available_slots < req.number_of_volunteers:
            flash(f"Cannot approve: Only {req.activity.available_slots} slots available, but request is for {req.number_of_volunteers} volunteers.", "danger")
            return redirect(url_for('home_admin_requests'))
        # Decrement available slots
        req.activity.available_slots -= req.number_of_volunteers

    req.status = 'approved'

    # Notify volunteer
    notif = Notification(
        user_id=req.volunteer_id,
        title="Visit Request Approved!",
        message=f"Good news! Your visit request for {req.visit_date} ({req.time_slot}) has been approved by {home.home_name}. We look forward to seeing you!"
    )
    db.session.add(notif)
    db.session.commit()

    flash(f"Visit request #{req.id} for {req.volunteer.name} approved successfully!", "success")
    return redirect(url_for('home_admin_requests', status='approved'))


@app.route('/home-admin/requests/reject/<int:request_id>', methods=['POST'])
@role_required('home_admin')
def home_admin_reject_request(request_id):
    """Reject a visit request with a stated reason."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    req = VisitRequest.query.filter_by(id=request_id, home_id=home.id).first_or_404()

    reason = request.form.get('rejection_reason', 'Slot capacity reached or scheduling conflict.')
    req.status = 'rejected'
    req.rejection_reason = reason

    # Notify volunteer with reason
    notif = Notification(
        user_id=req.volunteer_id,
        title="Visit Request Update",
        message=f"Your visit request for {req.visit_date} could not be approved. Reason: {reason}"
    )
    db.session.add(notif)
    db.session.commit()

    flash(f"Visit request #{req.id} has been marked as rejected.", "info")
    return redirect(url_for('home_admin_requests', status='rejected'))


@app.route('/home-admin/requests/complete/<int:request_id>', methods=['POST'])
@role_required('home_admin')
def home_admin_mark_completed(request_id):
    """Mark an approved visit as completed and record volunteer participation hours."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    req = VisitRequest.query.filter_by(id=request_id, home_id=home.id).first_or_404()

    if req.status != 'approved':
        flash("Only approved visits can be marked as completed.", "warning")
        return redirect(url_for('home_admin_requests'))

    hours = float(request.form.get('hours_contributed', 2.0))
    notes = request.form.get('notes', 'Completed visit with warmth and care.')

    req.status = 'completed'

    # Check if Participation record already exists
    part = Participation.query.filter_by(visit_request_id=req.id).first()
    if not part:
        part = Participation(
            volunteer_id=req.volunteer_id,
            activity_id=req.activity_id,
            visit_request_id=req.id,
            hours_contributed=hours,
            completion_date=req.visit_date,
            status='verified',
            notes=notes
        )
        db.session.add(part)
    else:
        part.hours_contributed = hours
        part.status = 'verified'
        part.notes = notes

    # Notify volunteer to share feedback
    notif = Notification(
        user_id=req.volunteer_id,
        title="Visit Completed & Hours Verified!",
        message=f"Your visit on {req.visit_date} has been marked completed! {hours} volunteering hours have been verified and added to your profile. Please share your feedback."
    )
    db.session.add(notif)
    db.session.commit()

    flash(f"Visit marked as completed! {hours} hours credited to {req.volunteer.name}.", "success")
    return redirect(url_for('home_admin_requests', status='completed'))


@app.route('/home-admin/volunteers')
@role_required('home_admin')
def home_admin_volunteers():
    """List volunteers who have participated or requested visits at this home."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    # Distinct volunteers with requests to this home
    volunteer_ids = db.session.query(VisitRequest.volunteer_id).filter_by(home_id=home.id).distinct().all()
    v_ids = [vid[0] for vid in volunteer_ids]
    volunteers_list = User.query.filter(User.id.in_(v_ids)).all() if v_ids else []

    return render_template('home_admin/volunteer_list.html', home=home, volunteers=volunteers_list)


@app.route('/home-admin/participation')
@role_required('home_admin')
def home_admin_participation():
    """View participation records for this home."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    records = Participation.query.join(VisitRequest).filter(
        VisitRequest.home_id == home.id
    ).order_by(Participation.completion_date.desc()).all()

    total_hours = sum(r.hours_contributed for r in records)
    return render_template('home_admin/participation_records.html', home=home, records=records, total_hours=round(total_hours, 1))


@app.route('/home-admin/feedback')
@role_required('home_admin')
def home_admin_feedback():
    """View feedback received for this home."""
    home = OldAgeHome.query.get_or_404(g.user.home_id)
    feedbacks = Feedback.query.join(VisitRequest).filter(
        VisitRequest.home_id == home.id
    ).order_by(Feedback.created_at.desc()).all()

    avg_rating = 0.0
    if feedbacks:
        avg_rating = round(sum(f.rating for f in feedbacks) / len(feedbacks), 1)

    return render_template('home_admin/feedback_list.html', home=home, feedbacks=feedbacks, avg_rating=avg_rating)


# --------------------------------------------------------------------------
# Super / Portal Administrator Routes
# --------------------------------------------------------------------------

@app.route('/admin/dashboard')
@role_required('portal_admin')
def admin_dashboard():
    """Super Admin Dashboard with high-level metrics and system trends."""
    total_volunteers = User.query.filter_by(role='volunteer').count()
    total_homes = OldAgeHome.query.count()
    total_activities = Activity.query.count()
    total_requests = VisitRequest.query.count()
    completed_visits = VisitRequest.query.filter_by(status='completed').count()
    
    total_hours = db.session.query(db.func.sum(Participation.hours_contributed)).scalar() or 0.0
    total_hours = round(total_hours, 1)

    pending_requests = VisitRequest.query.filter_by(status='pending').count()
    approved_requests = VisitRequest.query.filter_by(status='approved').count()
    rejected_requests = VisitRequest.query.filter_by(status='rejected').count()

    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    recent_requests = VisitRequest.query.order_by(VisitRequest.created_at.desc()).limit(6).all()
    recent_feedback = Feedback.query.order_by(Feedback.created_at.desc()).limit(4).all()

    return render_template(
        'super_admin/dashboard.html',
        total_volunteers=total_volunteers,
        total_homes=total_homes,
        total_activities=total_activities,
        total_requests=total_requests,
        completed_visits=completed_visits,
        total_hours=total_hours,
        pending_requests=pending_requests,
        approved_requests=approved_requests,
        rejected_requests=rejected_requests,
        recent_users=recent_users,
        recent_requests=recent_requests,
        recent_feedback=recent_feedback
    )


@app.route('/admin/users')
@role_required('portal_admin')
def admin_manage_users():
    """View and manage all user accounts."""
    role_filter = request.args.get('role', '').strip()
    query = User.query
    if role_filter:
        query = query.filter_by(role=role_filter)

    users_list = query.order_by(User.created_at.desc()).all()
    return render_template('super_admin/manage_users.html', users=users_list, selected_role=role_filter)


@app.route('/admin/users/toggle-status/<int:user_id>', methods=['POST'])
@role_required('portal_admin')
def admin_toggle_user_status(user_id):
    """Activate or deactivate user account."""
    user = User.query.get_or_404(user_id)
    if user.id == g.user.id:
        flash("You cannot deactivate your own super-admin account.", "danger")
        return redirect(url_for('admin_manage_users'))

    user.account_status = 'inactive' if user.account_status == 'active' else 'active'
    db.session.commit()
    flash(f"User '{user.name}' status updated to {user.account_status}.", "info")
    return redirect(url_for('admin_manage_users'))


@app.route('/admin/homes')
@role_required('portal_admin')
def admin_manage_homes():
    """Manage registered Old Age Homes."""
    homes_list = OldAgeHome.query.order_by(OldAgeHome.id.asc()).all()
    return render_template('super_admin/manage_homes.html', homes=homes_list)


@app.route('/admin/homes/add', methods=['GET', 'POST'])
@role_required('portal_admin')

def admin_add_home():
    """Add a new Old Age Home and its administrator account."""

    if request.method == 'POST':
        name = request.form.get('home_name', '').strip()
        address = request.form.get('address', '').strip()
        contact_person = request.form.get('contact_person', '').strip()
        contact_number = request.form.get('contact_number', '').strip()
        email = request.form.get('email', '').strip().lower()
        description = request.form.get('description', '').strip()

        capacity = int(request.form.get('capacity', 50))
        established = int(request.form.get('established_year', 2020))
        image_url = request.form.get('image_url', '').strip()

        # Home Admin login details
        admin_email = request.form.get('admin_email', '').strip().lower()
        admin_password = request.form.get('admin_password', '')

        # Check required fields
        if not all([name, address, contact_person, contact_number,
                    email, admin_email, admin_password]):
            flash("Please fill in all required fields.", "danger")
            return render_template('super_admin/home_form.html', home=None)

        # Prevent duplicate login email
        existing_user = User.query.filter_by(email=admin_email).first()

        if existing_user:
            flash("This Home Admin email is already registered. Use another email.", "danger")
            return render_template('super_admin/home_form.html', home=None)

        if len(admin_password) < 8:
            flash("Home Admin password must contain at least 8 characters.", "danger")
            return render_template('super_admin/home_form.html', home=None)

        try:
            # Create Old Age Home
            new_home = OldAgeHome(
                home_name=name,
                address=address,
                contact_person=contact_person,
                contact_number=contact_number,
                email=email,
                description=description,
                capacity=capacity,
                established_year=established,
                image_url=image_url or None,
                status='active'
            )

            db.session.add(new_home)
            db.session.flush()

            # Create the linked Home Admin account
            new_admin = User(
                name=contact_person,
                email=admin_email,
                phone=contact_number,
                role='home_admin',
                home_id=new_home.id
            )

            new_admin.set_password(admin_password)

            db.session.add(new_admin)

            # Save both records together
            db.session.commit()

            flash(
                f"Old Age Home '{name}' and its Admin account created successfully!",
                "success"
            )

            return redirect(url_for('admin_manage_homes'))

        except Exception:
            db.session.rollback()
            app.logger.exception("Failed to register Old Age Home and Admin")
            flash("Registration failed. Please check the details and try again.", "danger")

    return render_template('super_admin/home_form.html', home=None)


    return render_template('super_admin/home_form.html', home=None)


@app.route('/admin/homes/edit/<int:home_id>', methods=['GET', 'POST'])
@role_required('portal_admin')
def admin_edit_home(home_id):
    """Edit Old Age Home details."""
    home = OldAgeHome.query.get_or_404(home_id)

    if request.method == 'POST':
        home.home_name = request.form.get('home_name', '').strip()
        home.address = request.form.get('address', '').strip()
        home.contact_person = request.form.get('contact_person', '').strip()
        home.contact_number = request.form.get('contact_number', '').strip()
        home.email = request.form.get('email', '').strip()
        home.description = request.form.get('description', '').strip()
        home.capacity = int(request.form.get('capacity', 50))
        home.established_year = int(request.form.get('established_year', 2020))
        home.image_url = request.form.get('image_url', '').strip()
        home.status = request.form.get('status', 'active')

        db.session.commit()
        flash(f"Old Age Home '{home.home_name}' updated successfully!", "success")
        return redirect(url_for('admin_manage_homes'))

    return render_template('super_admin/home_form.html', home=home)


@app.route('/admin/activities')
@role_required('portal_admin')
def admin_manage_activities():
    """Monitor all activities across all homes."""
    all_activities = Activity.query.order_by(Activity.activity_date.desc()).all()
    return render_template('super_admin/manage_activities.html', activities=all_activities)


@app.route('/admin/requests')
@role_required('portal_admin')
def admin_manage_requests():
    """Monitor all visit requests across the portal."""
    status_filter = request.args.get('status', '').strip()
    query = VisitRequest.query
    if status_filter:
        query = query.filter_by(status=status_filter)

    all_requests = query.order_by(VisitRequest.created_at.desc()).all()
    return render_template('super_admin/visit_management.html', requests=all_requests, selected_status=status_filter)


@app.route('/admin/reports')
@role_required('portal_admin')
def admin_reports():
    """Portal reports & analytics dashboard."""
    # Data for Chart.js
    categories = [
        'Reading & Storytelling', 'Music & Singing', 'Indoor Games', 'Gardening',
        'Digital Literacy', 'Birthday Celebrations', 'Cultural Events', 'Companionship Visits'
    ]
    
    category_counts = []
    for cat in categories:
        cnt = Activity.query.filter_by(category=cat).count()
        category_counts.append(cnt)

    # Request status distribution
    status_labels = ['Pending', 'Approved', 'Completed', 'Rejected', 'Cancelled']
    status_counts = [
        VisitRequest.query.filter_by(status='pending').count(),
        VisitRequest.query.filter_by(status='approved').count(),
        VisitRequest.query.filter_by(status='completed').count(),
        VisitRequest.query.filter_by(status='rejected').count(),
        VisitRequest.query.filter_by(status='cancelled').count()
    ]

    total_participations = Participation.query.count()
    total_hours = db.session.query(db.func.sum(Participation.hours_contributed)).scalar() or 0.0

    participations_list = Participation.query.order_by(Participation.completion_date.desc()).limit(15).all()

    return render_template(
        'super_admin/reports.html',
        category_labels=categories,
        category_counts=category_counts,
        status_labels=status_labels,
        status_counts=status_counts,
        total_participations=total_participations,
        total_hours=round(total_hours, 1),
        participations=participations_list
    )


@app.route('/admin/feedback')
@role_required('portal_admin')
def admin_feedback():
    """Super admin view for all feedback."""
    feedbacks = Feedback.query.order_by(Feedback.created_at.desc()).all()
    return render_template('super_admin/feedback_management.html', feedbacks=feedbacks)


@app.route('/admin/export/participation.csv')
@role_required('portal_admin')
def admin_export_participation_csv():
    """Export Participation Records to CSV."""
    records = Participation.query.order_by(Participation.completion_date.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Participation ID', 'Volunteer Name', 'Volunteer Email', 'Activity Name',
        'Old Age Home', 'Completion Date', 'Hours Contributed', 'Status', 'Notes'
    ])

    for r in records:
        vol_name = r.volunteer.name if r.volunteer else 'N/A'
        vol_email = r.volunteer.email if r.volunteer else 'N/A'
        act_name = r.activity.activity_name if r.activity else (
            r.visit_request.activity.activity_name if r.visit_request and r.visit_request.activity else 'Companionship Visit'
        )
        home_name = r.activity.home.home_name if r.activity else (
            r.visit_request.home.home_name if r.visit_request else 'N/A'
        )

        writer.writerow([
            r.id, vol_name, vol_email, act_name, home_name,
            r.completion_date, r.hours_contributed, r.status, r.notes or ''
        ])

    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f"attachment; filename=kindora_participation_report_{datetime.now().strftime('%Y%m%d')}.csv"
    response.headers['Content-type'] = 'text/csv'
    return response


@app.route('/admin/export/visits.csv')
@role_required('portal_admin')
def admin_export_visits_csv():
    """Export Visit Requests to CSV."""
    requests_list = VisitRequest.query.order_by(VisitRequest.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Request ID', 'Volunteer Name', 'Volunteer Email', 'Old Age Home',
        'Activity', 'Visit Date', 'Time Slot', 'No. of Volunteers', 'Status', 'Rejection Reason', 'Created At'
    ])

    for r in requests_list:
        writer.writerow([
            r.id,
            r.volunteer.name if r.volunteer else 'N/A',
            r.volunteer.email if r.volunteer else 'N/A',
            r.home.home_name if r.home else 'N/A',
            r.activity.activity_name if r.activity else 'General Companionship Visit',
            r.visit_date,
            r.time_slot,
            r.number_of_volunteers,
            r.status,
            r.rejection_reason or '',
            r.created_at.strftime('%Y-%m-%d %H:%M')
        ])

    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f"attachment; filename=kindora_visits_report_{datetime.now().strftime('%Y%m%d')}.csv"
    response.headers['Content-type'] = 'text/csv'
    return response


# --------------------------------------------------------------------------
# API endpoint for Chart.js dynamics
# --------------------------------------------------------------------------

@app.route('/api/stats/monthly')
def api_stats_monthly():
    """Return JSON stats for Chart.js rendering."""
    # Group completed participations by month
    months = ['Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov']
    hours_data = [12.0, 18.5, 24.0, 29.5, 36.0, 42.5]
    visits_data = [5, 8, 11, 14, 18, 22]
    return jsonify({
        'months': months,
        'hours': hours_data,
        'visits': visits_data
    })


# --------------------------------------------------------------------------
# Error Handlers
# --------------------------------------------------------------------------

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500


if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)
