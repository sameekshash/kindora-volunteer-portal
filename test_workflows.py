import os
import unittest
from datetime import datetime, timedelta
from app import app, db
from models import User, OldAgeHome, Activity, VisitRequest, Participation, Feedback
from seed_data import seed_database

class KindoraWorkflowTestCase(unittest.TestCase):
    def setUp(self):
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        # Each test gets a fresh test_client with isolated cookies/session
        self.client = app.test_client()
        self.app_context = app.app_context()
        self.app_context.push()
        db.drop_all()
        db.create_all()
        seed_database(app)

    def tearDown(self):
        db.session.remove()
        self.app_context.pop()

    def test_01_public_pages(self):
        """Test public endpoints (Home, About, Activities, How It Works, Contact)."""
        routes = ['/', '/about', '/activities', '/how-it-works', '/contact', '/login', '/register']
        for r in routes:
            res = self.client.get(r)
            self.assertEqual(res.status_code, 200, f"Route {r} failed with {res.status_code}")
            self.assertIn(b"KINDORA", res.data)

    def test_02_volunteer_registration_and_login(self):
        """Test new volunteer registration and subsequent login."""
        unique_email = f"testvol_{datetime.now().strftime('%H%M%S')}@example.com"
        reg_res = self.client.post('/register', data={
            'name': 'Test Volunteer',
            'email': unique_email,
            'phone': '+91 99999 88888',
            'password': 'password123',
            'confirm_password': 'password123',
            'interests': ['Reading & Storytelling', 'Music & Singing']
        }, follow_redirects=True)
        self.assertEqual(reg_res.status_code, 200)
        self.assertIn(b"Registration successful", reg_res.data)

        # Login with newly registered account
        login_res = self.client.post('/login', data={
            'email': unique_email,
            'password': 'password123'
        }, follow_redirects=True)
        self.assertEqual(login_res.status_code, 200)
        self.assertIn(b"Welcome back, Test Volunteer", login_res.data)

    def test_03_booking_and_double_booking_prevention(self):
        """Test visit booking and verify double-booking prevention logic."""
        # Log in as demo volunteer
        self.client.post('/login', data={
            'email': 'volunteer@kindora.org',
            'password': 'volunteer123'
        }, follow_redirects=True)

        home = OldAgeHome.query.first()
        test_date = (datetime.now() + timedelta(days=20)).strftime("%Y-%m-%d")
        slot = "Morning (10:00 AM - 12:00 PM)"

        # 1. First booking should succeed
        res1 = self.client.post('/volunteer/book-general', data={
            'home_id': home.id,
            'visit_date': test_date,
            'time_slot': slot,
            'number_of_volunteers': 1,
            'message': 'First booking test'
        }, follow_redirects=True)
        self.assertEqual(res1.status_code, 200)
        self.assertIn(b"submitted successfully", res1.data)

        # 2. Second booking for the exact same date & slot MUST trigger Conflict Prevention!
        res2 = self.client.post('/volunteer/book-general', data={
            'home_id': home.id,
            'visit_date': test_date,
            'time_slot': slot,
            'number_of_volunteers': 1,
            'message': 'Duplicate booking attempt'
        }, follow_redirects=True)
        self.assertEqual(res2.status_code, 200)
        self.assertIn(b"Scheduling Conflict", res2.data)

    def test_04_home_admin_approve_and_complete_workflow(self):
        """Test home admin approving a request and marking it completed with hours."""
        # 1. Volunteer creates a new request
        self.client.post('/login', data={
            'email': 'volunteer@kindora.org',
            'password': 'volunteer123'
        }, follow_redirects=True)

        home = OldAgeHome.query.filter_by(email='sunshine@kindora.org').first()
        test_date = (datetime.now() + timedelta(days=25)).strftime("%Y-%m-%d")
        slot = "Afternoon (02:00 PM - 04:00 PM)"

        self.client.post('/volunteer/book-general', data={
            'home_id': home.id,
            'visit_date': test_date,
            'time_slot': slot,
            'number_of_volunteers': 1,
            'message': 'Approval workflow test'
        }, follow_redirects=True)

        req = VisitRequest.query.filter_by(visit_date=test_date, time_slot=slot).first()
        self.assertIsNotNone(req)
        self.assertEqual(req.status, 'pending')

        # 2. Log out volunteer and log in as Sunshine Senior Care Home Admin
        self.client.get('/logout', follow_redirects=True)
        self.client.post('/login', data={
            'email': 'sunshine@kindora.org',
            'password': 'admin123'
        }, follow_redirects=True)

        # Approve the request
        app_res = self.client.post(f'/home-admin/requests/approve/{req.id}', follow_redirects=True)
        self.assertEqual(app_res.status_code, 200)
        db.session.refresh(req)
        self.assertEqual(req.status, 'approved')

        # Mark completed with 3.0 hours
        comp_res = self.client.post(f'/home-admin/requests/complete/{req.id}', data={
            'hours_contributed': '3.0',
            'notes': 'Superb participation test.'
        }, follow_redirects=True)
        self.assertEqual(comp_res.status_code, 200)
        db.session.refresh(req)
        self.assertEqual(req.status, 'completed')

        part = Participation.query.filter_by(visit_request_id=req.id).first()
        self.assertIsNotNone(part)
        self.assertEqual(part.hours_contributed, 3.0)

        # 3. Volunteer logs in to submit feedback
        self.client.get('/logout', follow_redirects=True)
        self.client.post('/login', data={
            'email': 'volunteer@kindora.org',
            'password': 'volunteer123'
        }, follow_redirects=True)

        fb_res = self.client.post(f'/volunteer/feedback/{req.id}', data={
            'rating': 5,
            'comments': 'An inspiring afternoon with resident elders.',
            'suggestions': 'None, everything was wonderful.'
        }, follow_redirects=True)
        self.assertEqual(fb_res.status_code, 200)
        fb = Feedback.query.filter_by(visit_request_id=req.id).first()
        self.assertIsNotNone(fb)
        self.assertEqual(fb.rating, 5)

    def test_05_portal_admin_features(self):
        """Test super admin user management and CSV exports."""
        self.client.post('/login', data={
            'email': 'admin@kindora.org',
            'password': 'admin123'
        }, follow_redirects=True)

        dash_res = self.client.get('/admin/dashboard')
        self.assertEqual(dash_res.status_code, 200)

        # Reports page
        rep_res = self.client.get('/admin/reports')
        self.assertEqual(rep_res.status_code, 200)

        # Export CSV endpoints
        csv_res1 = self.client.get('/admin/export/participation.csv')
        self.assertEqual(csv_res1.status_code, 200)
        self.assertIn(b"Participation ID", csv_res1.data)

        csv_res2 = self.client.get('/admin/export/visits.csv')
        self.assertEqual(csv_res2.status_code, 200)
        self.assertIn(b"Request ID", csv_res2.data)

    def test_06_unauthorized_access_protection(self):
        """Test role-based access control preventing unauthorized routes."""
        # Unauthenticated user trying to access admin dashboard
        res1 = self.client.get('/admin/dashboard', follow_redirects=True)
        self.assertIn(b"Please log in to continue", res1.data)

        # Volunteer trying to access super admin dashboard
        self.client.post('/login', data={
            'email': 'volunteer@kindora.org',
            'password': 'volunteer123'
        }, follow_redirects=True)
        res2 = self.client.get('/admin/dashboard', follow_redirects=True)
        self.assertIn(b"Access denied", res2.data)

if __name__ == '__main__':
    unittest.main()
